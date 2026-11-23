"""Скрипт заполнения базы данных LexiCards тестовыми данными через SQLAlchemy ORM.

Запуск:
    python seed.py

Скрипт идемпотентен: его можно запускать повторно без создания дублей.
Если у тестовых пользователей остались заглушки password_hash из seed.sql,
они будут заменены на настоящие bcrypt-хэши (пароль по умолчанию: password123).
"""

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import Deck, DeckWord, Language, User, Word
from app.security import hash_password, verify_password

DEFAULT_TEST_PASSWORD = "password123"

LANGUAGES = [
    ("en", "Английский"),
    ("ru", "Русский"),
    ("de", "Немецкий"),
    ("es", "Испанский"),
    ("fr", "Французский"),
]

USERS = [
    {"display_name": "Илья", "email": "ilya@example.com", "password": DEFAULT_TEST_PASSWORD},
    {"display_name": "Максим", "email": "maxim@example.com", "password": DEFAULT_TEST_PASSWORD},
]

DECKS = [
    {
        "owner_email": "ilya@example.com",
        "title": "Программирование",
        "description": "Термины для бэкенда и документации",
        "source_language": "en",
        "target_language": "ru",
    },
    {
        "owner_email": "maxim@example.com",
        "title": "Базовый немецкий",
        "description": "Слова для старта",
        "source_language": "de",
        "target_language": "ru",
    },
]

WORDS = [
    {
        "word_text": "immutable",
        "translation": "неизменяемый",
        "transcription": "[ɪˈmjuːtəbl]",
        "example": "Tuples in Python are immutable.",
        "source_language": "en",
        "target_language": "ru",
        "creator_email": "ilya@example.com",
        "deck_title": "Программирование",
        "position": 1,
    },
    {
        "word_text": "gift",
        "translation": "подарок",
        "transcription": "[ɡɪft]",
        "example": "Thank you for the gift.",
        "source_language": "en",
        "target_language": "ru",
        "creator_email": "ilya@example.com",
        "deck_title": "Программирование",
        "position": 2,
    },
    {
        "word_text": "concurrency",
        "translation": "конкурентность",
        "transcription": "[kənˈkʌrənsi]",
        "example": "FastAPI handles concurrency efficiently.",
        "source_language": "en",
        "target_language": "ru",
        "creator_email": "ilya@example.com",
        "deck_title": "Программирование",
        "position": 3,
    },
    {
        "word_text": "Gift",
        "translation": "яд",
        "transcription": "[ɡɪft]",
        "example": "Dieses Kraut enthält Gift.",
        "source_language": "de",
        "target_language": "ru",
        "creator_email": "maxim@example.com",
        "deck_title": "Базовый немецкий",
        "position": 1,
    },
]


def seed() -> None:
    with SessionLocal() as db:
        # 1. Справочник языков
        for code, name in LANGUAGES:
            if db.get(Language, code) is None:
                db.add(Language(code=code, name=name))
        db.flush()

        # 2. Пользователи (с настоящими bcrypt-хэшами)
        users_by_email: dict[str, User] = {}
        for item in USERS:
            email = item["email"].lower()
            user = db.scalar(select(User).where(func.lower(User.email) == email))
            if user is None:
                user = User(
                    display_name=item["display_name"],
                    email=email,
                    password_hash=hash_password(item["password"]),
                )
                db.add(user)
                db.flush()
            elif not verify_password(item["password"], user.password_hash):
                # Обновляем заглушку из seed.sql вроде '$2b$12$examplehash1' на рабочий bcrypt-хэш
                if "examplehash" in user.password_hash:
                    user.password_hash = hash_password(item["password"])
            users_by_email[email] = user

        # 3. Наборы карточек
        decks_by_key: dict[tuple[str, str], Deck] = {}
        for item in DECKS:
            owner = users_by_email[item["owner_email"]]
            deck = db.scalar(
                select(Deck).where(
                    Deck.user_id == owner.id,
                    Deck.title == item["title"],
                )
            )
            if deck is None:
                deck = Deck(
                    user_id=owner.id,
                    title=item["title"],
                    description=item["description"],
                    source_language=item["source_language"],
                    target_language=item["target_language"],
                )
                db.add(deck)
                db.flush()
            decks_by_key[(item["owner_email"], item["title"])] = deck

        # 4. Слова и привязка к наборам
        for item in WORDS:
            creator = users_by_email[item["creator_email"]]
            word = db.scalar(
                select(Word).where(
                    Word.source_language == item["source_language"],
                    Word.target_language == item["target_language"],
                    func.lower(Word.word_text) == item["word_text"].lower(),
                    func.lower(Word.translation) == item["translation"].lower(),
                )
            )
            if word is None:
                word = Word(
                    word_text=item["word_text"],
                    translation=item["translation"],
                    transcription=item["transcription"],
                    example=item["example"],
                    source_language=item["source_language"],
                    target_language=item["target_language"],
                    created_by=creator.id,
                )
                db.add(word)
                db.flush()

            deck = decks_by_key[(item["creator_email"], item["deck_title"])]
            if db.get(DeckWord, (deck.id, word.id)) is None:
                db.add(
                    DeckWord(
                        deck_id=deck.id,
                        word_id=word.id,
                        position=item["position"],
                    )
                )

        db.commit()

    print("База данных успешно заполнена тестовыми данными.")
    print("Тестовые аккаунты для входа через POST /api/v1/auth/login:")
    for item in USERS:
        print(f"  - {item['email']} / {item['password']}")


if __name__ == "__main__":
    seed()
