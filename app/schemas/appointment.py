"""Navbat (`Appointment`) kirish va chiqish Pydantic v2 sxemalari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.appointment import AppointmentStatus, CancelledBy


class AppointmentCreate(BaseModel):
    """Navbat band qilish (`POST /api/v1/appointments`) kirish sxemasi (§12.8)."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "service_id": 5,
                    "time_slot_id": 104,
                    "note": "Soqolni ham to‘g‘rilab bersangiz",
                }
            ]
        },
    )

    service_id: int = Field(ge=1)
    time_slot_id: int = Field(ge=1)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("note", mode="after")
    @classmethod
    def clean_note(cls, value: str | None) -> str | None:
        """Izohdagi ortiqcha bo‘shliqlarni tozalaydi; bo‘sh satrni `None` ga aylantiradi."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AppointmentProviderSummary(BaseModel):
    """Navbat javobidagi qisqacha provider ma’lumotlari (§12.8)."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 3,
                    "business_name": "Barber Aziz",
                    "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
                    "phone_number": "+998901112233",
                }
            ]
        },
    )

    id: int
    business_name: str
    address: str
    phone_number: str


class AppointmentClientSummary(BaseModel):
    """Provider uchun navbat javobidagi mijoz ma’lumotlari."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 7,
                    "full_name": "Aziz Karimov",
                    "phone_number": "+998901234567",
                    "email": "aziz@example.com",
                }
            ]
        },
    )

    id: int
    full_name: str
    phone_number: str
    email: str


class AppointmentRead(BaseModel):
    """Navbat javob sxemasi (§12.8 va tarix maydonlari)."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 58,
                    "status": "pending",
                    "service_name": "Soch olish",
                    "price": 80000,
                    "note": "Soqolni ham to‘g‘rilab bersangiz",
                    "start_at": "2026-12-07T10:30:00+05:00",
                    "end_at": "2026-12-07T11:00:00+05:00",
                    "provider": {
                        "id": 3,
                        "business_name": "Barber Aziz",
                        "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
                        "phone_number": "+998901112233",
                    },
                    "created_at": "2026-12-01T12:40:00+05:00",
                    "confirmed_at": None,
                    "cancelled_at": None,
                    "cancelled_by": None,
                    "cancel_reason": None,
                }
            ]
        },
    )

    id: int
    status: AppointmentStatus
    service_name: str
    price: int
    note: str | None
    start_at: datetime
    end_at: datetime
    provider: AppointmentProviderSummary
    created_at: datetime
    confirmed_at: datetime | None = None
    cancelled_at: datetime | None = None
    cancelled_by: CancelledBy | None = None
    cancel_reason: str | None = None


class ProviderAppointmentRead(AppointmentRead):
    """Provider kabineti uchun mijoz ma’lumotlari bilan kengaytirilgan navbat sxemasi."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 58,
                    "status": "cancelled",
                    "service_name": "Soch olish",
                    "price": 80000,
                    "note": "Soqolni ham to‘g‘rilab bersangiz",
                    "start_at": "2026-12-07T10:30:00+05:00",
                    "end_at": "2026-12-07T11:00:00+05:00",
                    "provider": {
                        "id": 3,
                        "business_name": "Barber Aziz",
                        "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
                        "phone_number": "+998901112233",
                    },
                    "client": {
                        "id": 7,
                        "full_name": "Aziz Karimov",
                        "phone_number": "+998901234567",
                        "email": "aziz@example.com",
                    },
                    "created_at": "2026-12-01T12:40:00+05:00",
                    "confirmed_at": "2026-12-01T13:00:00+05:00",
                    "cancelled_at": "2026-12-06T18:05:00+05:00",
                    "cancelled_by": "provider",
                    "cancel_reason": "Kasal bo‘lib qoldim, boshqa kunga yoziling.",
                }
            ]
        },
    )

    client: AppointmentClientSummary


class ClientCancelRequest(BaseModel):
    """Mijoz tomonidan navbatni bekor qilish (`reason` ixtiyoriy) sxemasi."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"reason": "Rejalarim o‘zgarib qoldi."}]},
    )

    reason: str | None = Field(default=None, max_length=500)

    @field_validator("reason", mode="after")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        """Sabab matnidagi ortiqcha bo‘shliqlarni tozalaydi."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProviderCancelRequest(BaseModel):
    """Provider tomonidan navbatni bekor qilish (`reason` majburiy, 3–500 belgi, §12.9)."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{"reason": "Kasal bo‘lib qoldim, boshqa kunga yoziling."}]
        },
    )

    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason", mode="after")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        """Bekor qilish sababi kamida 3 ta mazmunli belgidan iborat bo‘lishini tekshiradi."""
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Bekor qilish sababi kamida 3 ta belgidan iborat bo‘lishi kerak.")
        return cleaned
