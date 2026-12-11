"""Vaqt slotlari (`TimeSlot`) Pydantic v2 sxemalari."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.time_slot import SlotStatus


class TimeSlotCreate(BaseModel):
    """Bitta slotni qo‘lda yaratish (`POST /api/v1/provider/slots`) kirish sxemasi."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "start_at": "2026-12-15T10:00:00+05:00",
                    "end_at": "2026-12-15T10:30:00+05:00",
                }
            ]
        },
    )

    start_at: datetime
    end_at: datetime

    @field_validator("start_at", "end_at", mode="after")
    @classmethod
    def require_timezone_aware(cls, value: datetime) -> datetime:
        """Kiruvchi sana-vaqt timezone offset bilan (timezone-aware) bo‘lishini talab qiladi."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Vaqt timezone bilan berilishi shart (masalan: 2026-12-15T10:00:00+05:00)."
            )
        return value

    @model_validator(mode="after")
    def validate_end_after_start(self) -> "TimeSlotCreate":
        """Tugash vaqti boshlanish vaqtidan keyin bo‘lishini tekshiradi."""
        if self.end_at <= self.start_at:
            raise ValueError("Tugash vaqti boshlanish vaqtidan keyin bo‘lishi kerak.")
        return self


class TimeSlotUpdate(BaseModel):
    """Slotni bloklash yoki blokdan chiqarish (`PATCH /api/v1/provider/slots/{slot_id}`)."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"status": "blocked"}]},
    )

    status: Literal[SlotStatus.AVAILABLE, SlotStatus.BLOCKED]


class TimeSlotRead(BaseModel):
    """Provider uchun vaqt sloti javob sxemasi."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 101,
                    "provider_id": 3,
                    "start_at": "2026-12-07T09:00:00+05:00",
                    "end_at": "2026-12-07T09:30:00+05:00",
                    "status": "available",
                    "created_at": "2026-12-01T11:00:00+05:00",
                }
            ]
        },
    )

    id: int
    provider_id: int
    start_at: datetime
    end_at: datetime
    status: SlotStatus
    created_at: datetime


class PublicTimeSlotRead(BaseModel):
    """Ochiq katalogda mijozga ko‘rsatiladigan bo‘sh slot javob sxemasi (§12.7)."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 101,
                    "start_at": "2026-12-07T09:00:00+05:00",
                    "end_at": "2026-12-07T09:30:00+05:00",
                }
            ]
        },
    )

    id: int
    start_at: datetime
    end_at: datetime


class SlotGenerateRequest(BaseModel):
    """Ish vaqti asosida slotlar generatsiyasi (`POST /api/v1/provider/slots/generate`) kirish sxemasi."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "date_from": "2026-12-07",
                    "date_to": "2026-12-13",
                    "slot_minutes": 30,
                }
            ]
        },
    )

    date_from: date
    date_to: date
    slot_minutes: int = Field(ge=15, le=240)

    @model_validator(mode="after")
    def validate_date_range(self) -> "SlotGenerateRequest":
        """Sana oralig‘i to‘g‘ri va 30 kundan oshmasligini tekshiradi (§7.4)."""
        if self.date_to < self.date_from:
            raise ValueError("Tugash sanasi boshlanish sanasidan oldin bo‘lishi mumkin emas.")
        if (self.date_to - self.date_from).days > 30:
            raise ValueError("Generatsiya oralig‘i 30 kundan oshmasligi kerak.")
        return self


class SlotGenerateResponse(BaseModel):
    """Slotlar generatsiyasi natijasi javob sxemasi."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"created": 100, "skipped": 0}]}
    )

    created: int
    skipped: int
