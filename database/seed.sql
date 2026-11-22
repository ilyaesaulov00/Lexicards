-- Справочник языков
INSERT INTO languages (code, name) VALUES
    ('en', 'Английский'),
    ('ru', 'Русский'),
    ('de', 'Немецкий'),
    ('es', 'Испанский'),
    ('fr', 'Французский');

-- Пользователи
INSERT INTO users (display_name, email, password_hash) VALUES
    ('Илья', 'ilya@example.com', '$2b$12$examplehash1'),
    ('Максим', 'maxim@example.com', '$2b$12$examplehash2');

-- Наборы карточек
INSERT INTO decks (user_id, title, description, source_language, target_language) VALUES
    (1, 'Программирование', 'Термины для бэкенда и документации', 'en', 'ru'),
    (2, 'Базовый немецкий', 'Слова для старта', 'de', 'ru');

-- Слова в общем каталоге
INSERT INTO words (word_text, translation, transcription, example, source_language, target_language, created_by) VALUES
    ('immutable', 'неизменяемый', '[ɪˈmjuːtəbl]', 'Tuples in Python are immutable.', 'en', 'ru', 1),
    ('gift', 'подарок', '[ɡɪft]', 'Thank you for the gift.', 'en', 'ru', 1),
    ('Gift', 'яд', '[ɡɪft]', 'Dieses Kraut enthält Gift.', 'de', 'ru', 2);

-- Привязка слов к наборам
INSERT INTO deck_words (deck_id, word_id, position) VALUES
    (1, 1, 1),
    (1, 2, 2),
    (2, 3, 1);

-- Рабочая выборка карточек набора 1
SELECT
    w.id,
    w.word_text,
    w.translation,
    w.transcription,
    w.example,
    dw.position
FROM deck_words dw
JOIN words w ON w.id = dw.word_id
WHERE dw.deck_id = 1
ORDER BY dw.position ASC;