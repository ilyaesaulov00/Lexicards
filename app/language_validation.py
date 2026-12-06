"""Offline, heuristic checks for the five languages in the project.

Shared vocabulary and homographs are inherently ambiguous. Frequency data is
used for Latin-script words; no text is sent to an external service.
"""
import re
import unicodedata
from functools import lru_cache

LATIN_LANGUAGES = ("de", "en", "es", "fr")
NAMES = {"de": "немецком", "en": "английском", "es": "испанском", "fr": "французском", "ru": "русском"}


@lru_cache(maxsize=8192)
def _frequency(word: str, language: str) -> float:
    from wordfreq import zipf_frequency

    return zipf_frequency(word, language)


def _matches_language(value: str, language: str) -> bool:
    value = unicodedata.normalize("NFC", value)
    letters = [c for c in value if c.isalpha()]
    if not letters:
        return False
    if language == "ru":
        return all(c.lower() in "абвгдеёжзийклмнопрстуфхцчшщъыьэюя" for c in letters)
    if language not in LATIN_LANGUAGES:
        # Do not impose an unrelated alphabet on languages added later.
        return True
    if not all("LATIN" in unicodedata.name(c, "") for c in letters):
        return False
    alphabets = {
        "en": "abcdefghijklmnopqrstuvwxyz",
        "de": "abcdefghijklmnopqrstuvwxyzäöüß",
        "es": "abcdefghijklmnopqrstuvwxyzáéíóúüñ",
        "fr": "abcdefghijklmnopqrstuvwxyzàâæçéèêëîïôœùûüÿ",
    }
    if not all(c.lower() in alphabets[language] for c in letters):
        return False
    tokens = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)*", value.lower(), re.UNICODE)
    for token in tokens:
        expected = _frequency(token, language)
        other = max(_frequency(token, code) for code in LATIN_LANGUAGES if code != language)
        # Unknown strings and clearly foreign words are rejected. Common words
        # shared by multiple languages are allowed rather than guessing intent.
        if expected < 2.0 or (expected < 3.8 and other - expected >= 1.0):
            return False
    return True


def validate_card_text(word: str, translation: str, source: str, target: str) -> str | None:
    for value, language, label, maximum in (
        (word, source, "Слово", 150), (translation, target, "Перевод", 250)
    ):
        if not value.strip() or len(value.strip()) > maximum:
            return f"{label}: введите от 1 до {maximum} символов."
        if not _matches_language(value, language):
            name = NAMES.get(language, language)
            return f"{label}: введите текст на {name} языке. Проверьте написание."
    return None
