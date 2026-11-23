from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import Deck, DeckWord, Language, User, Word
from app.schemas import (
    DeckCreate,
    DeckResponse,
    DeckUpdate,
    DeckWordCardResponse,
    DeckWordCreate,
    DeckWordUpdate,
)

router = APIRouter(prefix="/decks", tags=["Decks"])


def _get_owned_deck(deck_id: int, current_user: User, db: Session) -> Deck:
    deck = db.get(Deck, deck_id)
    if deck is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Набор не найден"
        )
    if deck.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав доступа к чужому набору",
        )
    return deck


def _validate_languages(source: str, target: str, db: Session) -> None:
    if source == target:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Исходный и целевой языки не могут совпадать",
        )
    existing = set(
        db.scalars(
            select(Language.code).where(Language.code.in_([source, target]))
        ).all()
    )
    missing = {source, target} - existing
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неизвестный код языка: {', '.join(sorted(missing))}",
        )


@router.get("", response_model=list[DeckResponse])
def list_my_decks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Deck)
        .where(Deck.user_id == current_user.id)
        .order_by(Deck.created_at.desc())
    )
    return db.scalars(stmt).all()


@router.post("", response_model=DeckResponse, status_code=status.HTTP_201_CREATED)
def create_deck(
    payload: DeckCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    src = payload.source_language.lower()
    tgt = payload.target_language.lower()
    _validate_languages(src, tgt, db)

    deck = Deck(
        user_id=current_user.id,
        title=payload.title,
        description=payload.description,
        source_language=src,
        target_language=tgt,
    )
    db.add(deck)
    db.commit()
    db.refresh(deck)
    return deck


@router.get("/{deck_id}", response_model=DeckResponse)
def get_deck(
    deck_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_owned_deck(deck_id, current_user, db)


@router.patch("/{deck_id}", response_model=DeckResponse)
def update_deck(
    deck_id: int,
    payload: DeckUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deck = _get_owned_deck(deck_id, current_user, db)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(deck, field, value)
    db.commit()
    db.refresh(deck)
    return deck


@router.delete("/{deck_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_deck(
    deck_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deck = _get_owned_deck(deck_id, current_user, db)
    db.delete(deck)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{deck_id}/words", response_model=list[DeckWordCardResponse])
def list_deck_words(
    deck_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_owned_deck(deck_id, current_user, db)
    rows = db.execute(
        select(Word, DeckWord.position, DeckWord.added_at)
        .join(DeckWord, DeckWord.word_id == Word.id)
        .where(DeckWord.deck_id == deck_id)
        .order_by(DeckWord.position.asc(), DeckWord.added_at.asc())
    ).all()

    return [
        DeckWordCardResponse(
            word_id=word.id,
            word_text=word.word_text,
            translation=word.translation,
            source_language=word.source_language,
            target_language=word.target_language,
            transcription=word.transcription,
            example=word.example,
            position=position,
            added_at=added_at,
        )
        for word, position, added_at in rows
    ]


@router.post(
    "/{deck_id}/words",
    response_model=DeckWordCardResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_word_to_deck(
    deck_id: int,
    payload: DeckWordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deck = _get_owned_deck(deck_id, current_user, db)
    word = db.get(Word, payload.word_id)
    if word is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Слово не найдено"
        )

    if (
        deck.source_language != word.source_language
        or deck.target_language != word.target_language
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Языковая пара слова не совпадает с языковой парой набора",
        )

    if db.get(DeckWord, (deck.id, word.id)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Слово уже добавлено в этот набор",
        )

    link = DeckWord(deck_id=deck.id, word_id=word.id, position=payload.position)
    db.add(link)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Слово уже добавлено в этот набор",
        )
    except DBAPIError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нарушение ограничений БД при добавлении слова в набор",
        )

    db.refresh(link)
    return DeckWordCardResponse(
        word_id=word.id,
        word_text=word.word_text,
        translation=word.translation,
        source_language=word.source_language,
        target_language=word.target_language,
        transcription=word.transcription,
        example=word.example,
        position=link.position,
        added_at=link.added_at,
    )


@router.patch("/{deck_id}/words/{word_id}", response_model=DeckWordCardResponse)
def update_word_position_in_deck(
    deck_id: int,
    word_id: int,
    payload: DeckWordUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_owned_deck(deck_id, current_user, db)
    link = db.get(DeckWord, (deck_id, word_id))
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Слово не найдено в указанном наборе",
        )

    link.position = payload.position
    db.commit()
    db.refresh(link)
    word = link.word
    return DeckWordCardResponse(
        word_id=word.id,
        word_text=word.word_text,
        translation=word.translation,
        source_language=word.source_language,
        target_language=word.target_language,
        transcription=word.transcription,
        example=word.example,
        position=link.position,
        added_at=link.added_at,
    )


@router.delete("/{deck_id}/words/{word_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_word_from_deck(
    deck_id: int,
    word_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_owned_deck(deck_id, current_user, db)
    link = db.get(DeckWord, (deck_id, word_id))
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Слово не найдено в указанном наборе",
        )
    db.delete(link)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
