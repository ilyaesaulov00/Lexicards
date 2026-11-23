-- 1. Создаём базу данных (выполнять отдельно, подключившись к postgres)
-- CREATE DATABASE lexicards ENCODING 'UTF8';

-- Подключаемся к lexicards и выполняем скрипт ниже:

-- Расширение для быстрого поиска по подстроке (ILIKE '%...%')
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 1. Справочник языков (убирает опечатки и дубли названий языков)
CREATE TABLE languages (
    code VARCHAR(10) PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- 2. Пользователи
CREATE TABLE users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    display_name VARCHAR(80) NOT NULL CHECK (length(trim(display_name)) > 0),
    email VARCHAR(255) NOT NULL CHECK (length(trim(email)) > 0),
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Регистронезависимая уникальность email (Test@mail.ru и test@mail.ru — одно и то же)
CREATE UNIQUE INDEX uq_users_email_lower ON users (LOWER(email));

-- 3. Наборы карточек
CREATE TABLE decks (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(120) NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT,
    source_language VARCHAR(10) NOT NULL
        REFERENCES languages(code) ON DELETE RESTRICT,
    target_language VARCHAR(10) NOT NULL
        REFERENCES languages(code) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_decks_different_languages CHECK (source_language <> target_language)
);

-- 4. Общий каталог слов
CREATE TABLE words (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    word_text VARCHAR(150) NOT NULL CHECK (length(trim(word_text)) > 0),
    translation VARCHAR(250) NOT NULL CHECK (length(trim(translation)) > 0),
    transcription VARCHAR(150),
    example TEXT,
    source_language VARCHAR(10) NOT NULL
        REFERENCES languages(code) ON DELETE RESTRICT,
    target_language VARCHAR(10) NOT NULL
        REFERENCES languages(code) ON DELETE RESTRICT,
    created_by INTEGER
        REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_words_different_languages CHECK (source_language <> target_language)
);

-- Защита от дублей в общем каталоге (одинаковая пара слово+перевод для тех же языков)
CREATE UNIQUE INDEX uq_words_lang_text_translation
    ON words (source_language, target_language, LOWER(word_text), LOWER(translation));

-- 5. Связующая таблица наборов и слов (M:N)
CREATE TABLE deck_words (
    deck_id INTEGER NOT NULL
        REFERENCES decks(id) ON DELETE CASCADE,
    word_id INTEGER NOT NULL
        REFERENCES words(id) ON DELETE CASCADE,
    position INTEGER NOT NULL DEFAULT 0 CHECK (position >= 0),
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (deck_id, word_id)
);

-- 6. Blacklist отозванных JWT-токенов (для POST /api/v1/auth/logout)
CREATE TABLE revoked_tokens (
    jti VARCHAR(36) PRIMARY KEY,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Индексы под частые запросы API
CREATE INDEX idx_decks_user_id ON decks(user_id);
CREATE INDEX idx_words_languages ON words(source_language, target_language);
CREATE INDEX idx_words_created_by ON words(created_by);
CREATE INDEX idx_deck_words_deck_position ON deck_words(deck_id, position);
CREATE INDEX idx_deck_words_word_id ON deck_words(word_id);
CREATE INDEX idx_words_word_text_trgm ON words USING GIN (word_text gin_trgm_ops);
CREATE INDEX idx_words_translation_trgm ON words USING GIN (translation gin_trgm_ops);
CREATE INDEX idx_revoked_tokens_expires_at ON revoked_tokens(expires_at);

-- Триггер: проверка совпадения языковой пары слова и набора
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

CREATE TRIGGER trg_check_deck_word_languages
BEFORE INSERT OR UPDATE ON deck_words
FOR EACH ROW
EXECUTE FUNCTION check_deck_word_languages();
