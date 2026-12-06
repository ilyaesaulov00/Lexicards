from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_db
from app.models import Deck, DeckWord, Language, RevokedToken, User, Word
from app.language_validation import validate_card_text
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(tags=["Web UI"])

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _get_optional_user(request: Request, db: Session) -> User | None:
    user_id = getattr(request.state, "user_id", None)
    return db.get(User, user_id) if user_id else None


# --- Главная ---
@router.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    user = _get_optional_user(request, db)
    if user:
        return RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)
    return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)


# --- Вход ---
@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    user = _get_optional_user(request, db)
    if user:
        return RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"user": None},
    )


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    if user is None or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"user": None, "error": "Неверный email или пароль", "email": email},
            status_code=400,
        )

    token = create_access_token(user.id)
    response = RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax")
    return response


# --- Регистрация ---
@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, db: Session = Depends(get_db)):
    user = _get_optional_user(request, db)
    if user:
        return RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"user": None},
    )


@router.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    display_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    normalized_email = email.strip().lower()
    existing = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    error = None
    if not display_name.strip() or len(display_name.strip()) > 80:
        error = "Введите имя длиной от 1 до 80 символов."
    elif not 6 <= len(password) or len(password.encode("utf-8")) > 72:
        error = "Пароль должен содержать не менее 6 символов и не более 72 байт."
    elif existing:
        error = "Пользователь с таким email уже существует"
    if error:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"user": None, "error": error, "email": email, "display_name": display_name},
            status_code=400,
        )

    user = User(
        display_name=display_name.strip(),
        email=normalized_email,
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    response = RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax")
    return response


# --- Выход (отзыв JWT) ---
@router.post("/logout")
def logout_submit(request: Request, db: Session = Depends(get_db)):
    payload = getattr(request.state, "token_payload", None)
    if payload:
        jti = payload["jti"]
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        if db.get(RevokedToken, jti) is None:
            db.add(RevokedToken(jti=jti, expires_at=expires_at))
            db.commit()

    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie("access_token")
    return response


# --- Дашборд наборов ---
@router.get("/decks", response_class=HTMLResponse)
def decks_page(request: Request, db: Session = Depends(get_db)):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    decks = db.scalars(
        select(Deck).where(Deck.user_id == user.id).order_by(Deck.created_at.desc())
    ).all()
    languages = db.scalars(select(Language).order_by(Language.code)).all()

    counts = dict(db.execute(select(DeckWord.deck_id, func.count()).join(Deck, Deck.id == DeckWord.deck_id).where(Deck.user_id == user.id).group_by(DeckWord.deck_id)).all())
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"user": user, "decks": decks, "languages": languages, "counts": counts},
    )


@router.post("/decks/create")
def create_deck_submit(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    source_language: str = Form(...),
    target_language: str = Form(...),
    db: Session = Depends(get_db),
):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    if source_language != target_language and title.strip():
        deck = Deck(
            user_id=user.id,
            title=title.strip(),
            description=description.strip() or None,
            source_language=source_language,
            target_language=target_language,
        )
        db.add(deck)
        db.commit()

    return RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)


@router.post("/decks/{deck_id}/delete")
def delete_deck_submit(deck_id: int, request: Request, db: Session = Depends(get_db)):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    deck = db.get(Deck, deck_id)
    if deck and deck.user_id == user.id:
        db.delete(deck)
        db.commit()

    return RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)


# --- Изучение карточек набора ---
@router.get("/decks/{deck_id}", response_class=HTMLResponse)
def deck_study_page(deck_id: int, request: Request, db: Session = Depends(get_db)):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    deck = db.get(Deck, deck_id)
    if not deck or deck.user_id != user.id:
        return RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)

    return _render_deck(request, db, user, deck)


def _render_deck(request, db, user, deck, word_error=None, values=None):
    cards = db.execute(
        select(Word, DeckWord.position)
        .join(DeckWord, DeckWord.word_id == Word.id)
        .where(DeckWord.deck_id == deck.id)
        .order_by(DeckWord.position.asc(), DeckWord.added_at.asc())
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="deck_study.html",
        context={"user": user, "deck": deck, "cards": cards,
                 "study_cards": [_word_data(word) for word, _ in cards],
                 "word_error": word_error, "values": values},
        status_code=400 if word_error else 200,
    )


@router.post("/decks/{deck_id}/words/create")
def add_new_word_to_deck_submit(
    deck_id: int,
    request: Request,
    word_text: str = Form(...),
    translation: str = Form(...),
    transcription: str = Form(""),
    example: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    deck = db.get(Deck, deck_id)
    if not deck or deck.user_id != user.id:
        return RedirectResponse(url="/decks", status_code=status.HTTP_302_FOUND)

    values = dict(word_text=word_text, translation=translation, transcription=transcription, example=example)
    error = validate_card_text(word_text, translation, deck.source_language, deck.target_language)
    if len(transcription.strip()) > 150:
        error = "Транскрипция должна содержать не более 150 символов."
    if error:
        return _render_deck(request, db, user, deck, error, values)

    word = db.scalar(
        select(Word).where(
            Word.source_language == deck.source_language,
            Word.target_language == deck.target_language,
            func.lower(Word.word_text) == word_text.strip().lower(),
            func.lower(Word.translation) == translation.strip().lower(),
        )
    )
    try:
        if word is None:
            word = Word(
                word_text=word_text.strip(), translation=translation.strip(),
                transcription=transcription.strip() or None, example=example.strip() or None,
                source_language=deck.source_language, target_language=deck.target_language,
                created_by=user.id,
            )
            db.add(word)
            db.flush()
        if db.get(DeckWord, (deck.id, word.id)) is not None:
            return _render_deck(request, db, user, deck, "Слово уже есть в этом наборе", values)
        db.add(DeckWord(deck_id=deck.id, word_id=word.id, position=0))
        db.commit()
    except IntegrityError:
        db.rollback()
        return _render_deck(request, db, user, deck, "Не удалось добавить слово: возможен дубликат. Попробуйте снова.", values)

    return RedirectResponse(url=f"/decks/{deck_id}", status_code=status.HTTP_302_FOUND)


@router.post("/decks/{deck_id}/words/{word_id}/remove")
def remove_word_from_deck_submit(
    deck_id: int, word_id: int, request: Request, db: Session = Depends(get_db)
):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    deck = db.get(Deck, deck_id)
    if deck and deck.user_id == user.id:
        link = db.get(DeckWord, (deck_id, word_id))
        if link:
            db.delete(link)
            db.commit()

    return RedirectResponse(url=f"/decks/{deck_id}", status_code=status.HTTP_302_FOUND)


def _word_data(word):
    return dict(id=word.id, word_text=word.word_text, translation=word.translation,
                transcription=word.transcription, example=word.example,
                source_language=word.source_language, target_language=word.target_language)


# --- Общий каталог слов ---
@router.get("/words", response_class=HTMLResponse)
def words_catalog_page(
    request: Request, search: str = "", source_language: str = "", target_language: str = "", db: Session = Depends(get_db)
):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    stmt = select(Word).order_by(Word.id.desc())
    if search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Word.word_text.ilike(pattern), Word.translation.ilike(pattern)))
    if source_language:
        stmt = stmt.where(Word.source_language == source_language)
    if target_language:
        stmt = stmt.where(Word.target_language == target_language)

    words = db.scalars(stmt.limit(50)).all()
    user_decks = db.scalars(select(Deck).where(Deck.user_id == user.id)).all()

    return templates.TemplateResponse(
        request=request,
        name="words_catalog.html",
        context={
            "user": user,
            "words": words,
            "user_decks": user_decks,
            "search": search, "source_language": source_language, "target_language": target_language,
            "languages": db.scalars(select(Language).order_by(Language.code)).all(),
            "catalog_data": [_word_data(word) for word in words],
            "deck_data": [dict(id=d.id, title=d.title, source_language=d.source_language, target_language=d.target_language) for d in user_decks],
        },
    )


@router.post("/words/{word_id}/add-to-deck")
def add_existing_word_to_deck(
    word_id: int,
    request: Request,
    deck_id: int = Form(...),
    db: Session = Depends(get_db),
):
    user = _get_optional_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    deck = db.get(Deck, deck_id)
    word = db.get(Word, word_id)
    if (
        deck
        and word
        and deck.user_id == user.id
        and deck.source_language == word.source_language
        and deck.target_language == word.target_language
        and db.get(DeckWord, (deck.id, word.id)) is None
    ):
        db.add(DeckWord(deck_id=deck.id, word_id=word.id, position=0))
        db.commit()

    return RedirectResponse(url="/words", status_code=status.HTTP_302_FOUND)
