from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Language(Base):
    __tablename__ = "languages"

    code: Mapped[str] = mapped_column(String(10), primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(trim(display_name)) > 0", name="users_display_name_check"),
        CheckConstraint("length(trim(email)) > 0", name="users_email_check"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    decks: Mapped[list["Deck"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    words: Mapped[list["Word"]] = relationship(back_populates="creator")


class Deck(Base):
    __tablename__ = "decks"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="decks_title_check"),
        CheckConstraint(
            "source_language <> target_language",
            name="chk_decks_different_languages",
        ),
        Index("idx_decks_user_id", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_language: Mapped[str] = mapped_column(
        String(10), ForeignKey("languages.code", ondelete="RESTRICT"), nullable=False
    )
    target_language: Mapped[str] = mapped_column(
        String(10), ForeignKey("languages.code", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    owner: Mapped["User"] = relationship(back_populates="decks")
    deck_words: Mapped[list["DeckWord"]] = relationship(
        back_populates="deck", cascade="all, delete-orphan"
    )


class Word(Base):
    __tablename__ = "words"
    __table_args__ = (
        CheckConstraint("length(trim(word_text)) > 0", name="words_word_text_check"),
        CheckConstraint("length(trim(translation)) > 0", name="words_translation_check"),
        CheckConstraint(
            "source_language <> target_language",
            name="chk_words_different_languages",
        ),
        Index("idx_words_languages", "source_language", "target_language"),
        Index("idx_words_created_by", "created_by"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    word_text: Mapped[str] = mapped_column(String(150), nullable=False)
    translation: Mapped[str] = mapped_column(String(250), nullable=False)
    transcription: Mapped[str | None] = mapped_column(String(150), nullable=True)
    example: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_language: Mapped[str] = mapped_column(
        String(10), ForeignKey("languages.code", ondelete="RESTRICT"), nullable=False
    )
    target_language: Mapped[str] = mapped_column(
        String(10), ForeignKey("languages.code", ondelete="RESTRICT"), nullable=False
    )
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    creator: Mapped["User | None"] = relationship(back_populates="words")
    deck_words: Mapped[list["DeckWord"]] = relationship(
        back_populates="word", cascade="all, delete-orphan"
    )


class DeckWord(Base):
    __tablename__ = "deck_words"
    __table_args__ = (
        CheckConstraint("position >= 0", name="deck_words_position_check"),
        Index("idx_deck_words_deck_position", "deck_id", "position"),
        Index("idx_deck_words_word_id", "word_id"),
    )

    deck_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("decks.id", ondelete="CASCADE"), primary_key=True
    )
    word_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("words.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    deck: Mapped["Deck"] = relationship(back_populates="deck_words")
    word: Mapped["Word"] = relationship(back_populates="deck_words")


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"
    __table_args__ = (
        Index("idx_revoked_tokens_expires_at", "expires_at"),
    )

    jti: Mapped[str] = mapped_column(String(36), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
