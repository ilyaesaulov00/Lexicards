"""Initial LexiCards schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-23 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table(
        "languages",
        sa.Column("code", sa.String(length=10), primary_key=True),
        sa.Column("name", sa.String(length=50), nullable=False, unique=True),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("display_name", sa.String(length=80), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("length(trim(display_name)) > 0", name="users_display_name_check"),
        sa.CheckConstraint("length(trim(email)) > 0", name="users_email_check"),
    )
    op.execute("CREATE UNIQUE INDEX uq_users_email_lower ON users (LOWER(email))")

    op.create_table(
        "decks",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "source_language",
            sa.String(length=10),
            sa.ForeignKey("languages.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "target_language",
            sa.String(length=10),
            sa.ForeignKey("languages.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("length(trim(title)) > 0", name="decks_title_check"),
        sa.CheckConstraint(
            "source_language <> target_language",
            name="chk_decks_different_languages",
        ),
    )

    op.create_table(
        "words",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("word_text", sa.String(length=150), nullable=False),
        sa.Column("translation", sa.String(length=250), nullable=False),
        sa.Column("transcription", sa.String(length=150), nullable=True),
        sa.Column("example", sa.Text(), nullable=True),
        sa.Column(
            "source_language",
            sa.String(length=10),
            sa.ForeignKey("languages.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "target_language",
            sa.String(length=10),
            sa.ForeignKey("languages.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("length(trim(word_text)) > 0", name="words_word_text_check"),
        sa.CheckConstraint("length(trim(translation)) > 0", name="words_translation_check"),
        sa.CheckConstraint(
            "source_language <> target_language",
            name="chk_words_different_languages",
        ),
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_words_lang_text_translation "
        "ON words (source_language, target_language, LOWER(word_text), LOWER(translation))"
    )

    op.create_table(
        "deck_words",
        sa.Column(
            "deck_id",
            sa.Integer(),
            sa.ForeignKey("decks.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "word_id",
            sa.Integer(),
            sa.ForeignKey("words.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("position", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "added_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("position >= 0", name="deck_words_position_check"),
    )

    op.create_index("idx_decks_user_id", "decks", ["user_id"])
    op.create_index("idx_words_languages", "words", ["source_language", "target_language"])
    op.create_index("idx_words_created_by", "words", ["created_by"])
    op.create_index("idx_deck_words_deck_position", "deck_words", ["deck_id", "position"])
    op.create_index("idx_deck_words_word_id", "deck_words", ["word_id"])
    op.execute("CREATE INDEX idx_words_word_text_trgm ON words USING GIN (word_text gin_trgm_ops)")
    op.execute("CREATE INDEX idx_words_translation_trgm ON words USING GIN (translation gin_trgm_ops)")

    op.execute(
        """
        CREATE OR REPLACE FUNCTION check_deck_word_languages()
        RETURNS TRIGGER AS $$
        DECLARE
            v_deck_src VARCHAR(10);
            v_deck_tgt VARCHAR(10);
            v_word_src VARCHAR(10);
            v_word_tgt VARCHAR(10);
        BEGIN
            SELECT source_language, target_language
            INTO v_deck_src, v_deck_tgt
            FROM decks
            WHERE id = NEW.deck_id;

            SELECT source_language, target_language
            INTO v_word_src, v_word_tgt
            FROM words
            WHERE id = NEW.word_id;

            IF v_deck_src <> v_word_src OR v_deck_tgt <> v_word_tgt THEN
                RAISE EXCEPTION 'Языковая пара слова (% -> %) не совпадает с языковой парой набора (% -> %)',
                    v_word_src, v_word_tgt, v_deck_src, v_deck_tgt;
            END IF;

            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_check_deck_word_languages
        BEFORE INSERT OR UPDATE ON deck_words
        FOR EACH ROW
        EXECUTE FUNCTION check_deck_word_languages();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_check_deck_word_languages ON deck_words")
    op.execute("DROP FUNCTION IF EXISTS check_deck_word_languages()")
    op.drop_table("deck_words")
    op.drop_table("words")
    op.drop_table("decks")
    op.drop_table("users")
    op.drop_table("languages")
