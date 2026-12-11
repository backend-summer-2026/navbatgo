"""Xizmat (`Service`) kirish va chiqish Pydantic v2 sxemalari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ServiceCreate(BaseModel):
    """Yangi xizmat qo‘shish (`POST /api/v1/provider/services`) kirish sxemasi."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Soch olish",
                    "description": "Klassik yoki zamonaviy soch turmagi",
                    "price": 80000,
                    "duration_minutes": 30,
                }
            ]
        }
    )

    name: str = Field(min_length=2, max_length=150)
    description: str | None = None
    price: int = Field(ge=0)
    duration_minutes: int = Field(ge=5, le=480)

    @field_validator("name", mode="after")
    @classmethod
    def strip_name(cls, value: str) -> str:
        """Xizmat nomidagi ortiqcha bo‘shliqlarni tozalaydi."""
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Xizmat nomi kamida 2 ta belgidan iborat bo‘lishi kerak.")
        return cleaned


class ServiceUpdate(BaseModel):
    """Xizmatni tahrirlash (`PATCH /api/v1/provider/services/{service_id}`) sxemasi."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "price": 90000,
                    "duration_minutes": 45,
                    "is_active": True,
                }
            ]
        },
    )

    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    price: int | None = Field(default=None, ge=0)
    duration_minutes: int | None = Field(default=None, ge=5, le=480)
    is_active: bool | None = None

    @field_validator("name", mode="after")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        """Yuborilgan xizmat nomidagi ortiqcha bo‘shliqlarni tozalaydi."""
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Xizmat nomi kamida 2 ta belgidan iborat bo‘lishi kerak.")
        return cleaned


class ServiceRead(BaseModel):
    """Xizmat javob sxemasi."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 5,
                    "provider_id": 3,
                    "name": "Soch olish",
                    "description": "Klassik yoki zamonaviy soch turmagi",
                    "price": 80000,
                    "duration_minutes": 30,
                    "is_active": True,
                    "created_at": "2026-12-01T10:25:00+05:00",
                }
            ]
        },
    )

    id: int
    provider_id: int
    name: str
    description: str | None
    price: int
    duration_minutes: int
    is_active: bool
    created_at: datetime
