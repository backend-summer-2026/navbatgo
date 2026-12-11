"""Foydalanuvchi (User) kirish va chiqish Pydantic v2 sxemalari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user import UserRole

PHONE_REGEX = r"^\+998\d{9}$"


class UserCreate(BaseModel):
    """Ro‘yxatdan o‘tish (`POST /api/v1/auth/register`) kirish sxemasi."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "email": "aziz@example.com",
                    "password": "StrongPass123!",
                    "full_name": "Aziz Karimov",
                    "phone_number": "+998901234567",
                    "role": "client",
                }
            ]
        }
    )

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    phone_number: str = Field(pattern=PHONE_REGEX)
    role: UserRole

    @field_validator("email", mode="after")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        """Emailni kichik harfga keltirib normallashtiradi."""
        return str(value).strip().lower()

    @field_validator("full_name", mode="after")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        """Ism-familiyadagi ortiqcha bo‘shliqlarni tozalaydi."""
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Ism-familiya kamida 2 ta belgidan iborat bo‘lishi kerak.")
        return cleaned

    @field_validator("password", mode="after")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        """Parolda kamida bitta harf va bitta raqam borligini tekshiradi."""
        has_letter = any(ch.isalpha() for ch in value)
        has_digit = any(ch.isdigit() for ch in value)
        if not (has_letter and has_digit):
            raise ValueError("Parol kamida bitta harf va bitta raqamdan iborat bo‘lishi kerak.")
        return value


class UserUpdate(BaseModel):
    """Foydalanuvchi profilini tahrirlash (`PATCH /api/v1/auth/me`) sxemasi."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "full_name": "Azizbek Karimov",
                    "phone_number": "+998901234568",
                }
            ]
        },
    )

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone_number: str | None = Field(default=None, pattern=PHONE_REGEX)

    @field_validator("full_name", mode="after")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        """Yuborilgan ism-familiyadagi ortiqcha bo‘shliqlarni tozalaydi."""
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Ism-familiya kamida 2 ta belgidan iborat bo‘lishi kerak.")
        return cleaned


class UserRead(BaseModel):
    """Foydalanuvchi javob sxemasi (parolsiz)."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 7,
                    "email": "aziz@example.com",
                    "full_name": "Aziz Karimov",
                    "phone_number": "+998901234567",
                    "role": "client",
                    "telegram_linked": False,
                    "created_at": "2026-12-01T10:15:00+05:00",
                }
            ]
        },
    )

    id: int
    email: EmailStr
    full_name: str
    phone_number: str
    role: UserRole
    telegram_linked: bool
    created_at: datetime
