from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _strip_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Поле не может быть пустым")
    return cleaned


# --- Auth & Users ---

class UserRegister(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, v: str) -> str:
        return _strip_required(v)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: int
    display_name: str
    email: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=128)


class MessageResponse(BaseModel):
    detail: str


# --- Languages ---

class LanguageResponse(BaseModel):
    code: str
    name: str

    model_config = ConfigDict(from_attributes=True)


# --- Decks ---

class DeckCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    description: str | None = None
    source_language: str = Field(..., min_length=2, max_length=10)
    target_language: str = Field(..., min_length=2, max_length=10)

    @field_validator("title", "source_language", "target_language")
    @classmethod
    def validate_required_fields(cls, v: str) -> str:
        return _strip_required(v)


class DeckUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str | None) -> str | None:
        return _strip_required(v) if v is not None else None


class DeckResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str | None
    source_language: str
    target_language: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Words ---

class WordCreate(BaseModel):
    word_text: str = Field(..., min_length=1, max_length=150)
    translation: str = Field(..., min_length=1, max_length=250)
    source_language: str = Field(..., min_length=2, max_length=10)
    target_language: str = Field(..., min_length=2, max_length=10)
    transcription: str | None = Field(default=None, max_length=150)
    example: str | None = None

    @field_validator("word_text", "translation", "source_language", "target_language")
    @classmethod
    def validate_required_fields(cls, v: str) -> str:
        return _strip_required(v)


class WordUpdate(BaseModel):
    word_text: str | None = Field(default=None, min_length=1, max_length=150)
    translation: str | None = Field(default=None, min_length=1, max_length=250)
    transcription: str | None = Field(default=None, max_length=150)
    example: str | None = None

    @field_validator("word_text", "translation")
    @classmethod
    def validate_optional_required(cls, v: str | None) -> str | None:
        return _strip_required(v) if v is not None else None


class WordResponse(BaseModel):
    id: int
    word_text: str
    translation: str
    source_language: str
    target_language: str
    transcription: str | None
    example: str | None
    created_by: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Deck Words ---

class DeckWordCreate(BaseModel):
    word_id: int = Field(..., ge=1)
    position: int = Field(default=0, ge=0)


class DeckWordUpdate(BaseModel):
    position: int = Field(..., ge=0)


class DeckWordCardResponse(BaseModel):
    word_id: int
    word_text: str
    translation: str
    source_language: str
    target_language: str
    transcription: str | None
    example: str | None
    position: int
    added_at: datetime
