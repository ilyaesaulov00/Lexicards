from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.language_validation import validate_card_text
from app.models import Language, User, Word
from app.schemas import WordCreate, WordResponse, WordUpdate

router = APIRouter(prefix="/words", tags=["Words"])


@router.get("", response_model=list[WordResponse])
def list_words(
    search: str | None = Query(default=None, description="Поиск по слову или переводу"),
    source_language: str | None = Query(default=None),
    target_language: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Word)
    if source_language:
        stmt = stmt.where(Word.source_language == source_language.lower())
    if target_language:
        stmt = stmt.where(Word.target_language == target_language.lower())
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(Word.word_text.ilike(pattern), Word.translation.ilike(pattern))
        )

    stmt = stmt.order_by(Word.id.desc()).offset(offset).limit(limit)
    return db.scalars(stmt).all()


@router.post("", response_model=WordResponse, status_code=status.HTTP_201_CREATED)
def create_word(
    payload: WordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    src = payload.source_language.lower()
    tgt = payload.target_language.lower()
    if src == tgt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Исходный и целевой языки не могут совпадать",
        )

    existing_langs = set(
        db.scalars(select(Language.code).where(Language.code.in_([src, tgt]))).all()
    )
    missing = {src, tgt} - existing_langs
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неизвестный код языка: {', '.join(sorted(missing))}",
        )

    error = validate_card_text(payload.word_text, payload.translation, src, tgt)
    if error:
        raise HTTPException(status_code=400, detail=error)

    word = Word(
        word_text=payload.word_text,
        translation=payload.translation,
        source_language=src,
        target_language=tgt,
        transcription=payload.transcription,
        example=payload.example,
        created_by=current_user.id,
    )
    db.add(word)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Такое слово с этим переводом уже существует для данной языковой пары",
        )

    db.refresh(word)
    return word


@router.get("/{word_id}", response_model=WordResponse)
def get_word(
    word_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    word = db.get(Word, word_id)
    if word is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Слово не найдено"
        )
    return word


@router.patch("/{word_id}", response_model=WordResponse)
def update_word(
    word_id: int,
    payload: WordUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    word = db.get(Word, word_id)
    if word is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Слово не найдено"
        )
    if word.created_by is not None and word.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Изменять слово может только его автор",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "word_text" in updates or "translation" in updates:
        if any(updates.get(key, "") is None for key in ("word_text", "translation")):
            raise HTTPException(status_code=400, detail="Слово и перевод обязательны")
        error = validate_card_text(updates.get("word_text", word.word_text), updates.get("translation", word.translation), word.source_language, word.target_language)
        if error:
            raise HTTPException(status_code=400, detail=error)
    for field, value in updates.items():
        setattr(word, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Конфликт: такая пара слово–перевод уже есть в каталоге",
        )

    db.refresh(word)
    return word


@router.delete("/{word_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_word(
    word_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    word = db.get(Word, word_id)
    if word is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Слово не найдено"
        )
    if word.created_by is not None and word.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Удалять слово может только его автор",
        )
    db.delete(word)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
