"""Xizmat ko‘rsatuvchi profili (`ServiceProvider`) Pydantic v2 sxemalari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.provider import ProviderCategory
from app.schemas.user import PHONE_REGEX


class ProviderCreate(BaseModel):
    """Provider profilini yaratish (`POST /api/v1/provider/profile`) kirish sxemasi."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "business_name": "Barber Aziz",
                    "category": "barbershop",
                    "description": "Erkaklar sartaroshxonasi. 10 yillik tajriba.",
                    "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
                    "phone_number": "+998901112233",
                }
            ]
        }
    )

    business_name: str = Field(min_length=2, max_length=150)
    category: ProviderCategory
    description: str | None = None
    address: str = Field(min_length=2, max_length=255)
    phone_number: str = Field(pattern=PHONE_REGEX)

    @field_validator("business_name", "address", mode="after")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Majburiy matn maydonlaridagi ortiqcha bo‘shliqlarni tozalaydi."""
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Maydon kamida 2 ta belgidan iborat bo‘lishi kerak.")
        return cleaned


class ProviderUpdate(BaseModel):
    """Provider profilini tahrirlash (`PATCH /api/v1/provider/profile`) kirish sxemasi."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "business_name": "Barber Aziz Pro",
                    "address": "Toshkent, Chilonzor 10-kvartal, 5-uy",
                    "is_active": True,
                }
            ]
        },
    )

    business_name: str | None = Field(default=None, min_length=2, max_length=150)
    category: ProviderCategory | None = None
    description: str | None = None
    address: str | None = Field(default=None, min_length=2, max_length=255)
    phone_number: str | None = Field(default=None, pattern=PHONE_REGEX)
    is_active: bool | None = None

    @field_validator("business_name", "address", mode="after")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        """Ixtiyoriy matn maydonlari berilgan bo‘lsa ortiqcha bo‘shliqlarni tozalaydi."""
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Maydon kamida 2 ta belgidan iborat bo‘lishi kerak.")
        return cleaned


class ProviderRead(BaseModel):
    """Provider profili javob sxemasi."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 3,
                    "user_id": 2,
                    "business_name": "Barber Aziz",
                    "category": "barbershop",
                    "description": "Erkaklar sartaroshxonasi. 10 yillik tajriba.",
                    "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
                    "phone_number": "+998901112233",
                    "is_active": True,
                    "created_at": "2026-12-01T10:20:00+05:00",
                }
            ]
        },
    )

    id: int
    user_id: int
    business_name: str
    category: ProviderCategory
    description: str | None
    address: str
    phone_number: str
    is_active: bool
    created_at: datetime
