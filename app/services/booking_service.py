"""Navbat band qilish va status mashinasi biznes logika servisi (`booking_service.py`)."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import BusinessError
from app.core.time import get_timezone, get_utc_now
from app.models.appointment import Appointment, AppointmentStatus, CancelledBy
from app.models.provider import ServiceProvider
from app.models.service import Service
from app.models.time_slot import SlotStatus, TimeSlot
from app.models.user import User
from app.schemas.appointment import AppointmentCreate

ALLOWED_TRANSITIONS: dict[AppointmentStatus, set[AppointmentStatus]] = {
    AppointmentStatus.PENDING: {
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.CANCELLED,
    },
    AppointmentStatus.CONFIRMED: {
        AppointmentStatus.CANCELLED,
        AppointmentStatus.COMPLETED,
    },
    AppointmentStatus.CANCELLED: set(),
    AppointmentStatus.COMPLETED: set(),
}


def _ensure_transition(current: AppointmentStatus, target: AppointmentStatus) -> None:
    """Navbat statusi o‘tishi `ALLOWED_TRANSITIONS` bo‘yicha ruxsat etilganini tekshiradi (BR-11)."""
    if target not in ALLOWED_TRANSITIONS[current]:
        raise BusinessError(
            "invalid_status_transition",
            "Navbatni bu holatga o‘tkazib bo‘lmaydi.",
            409,
        )


def _load_appointment(db: Session, appointment_id: int) -> Appointment | None:
    """Navbatni bog‘langan `provider`, `time_slot` va `client` bilan bitta so‘rovda yuklaydi."""
    return db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.provider),
            joinedload(Appointment.time_slot),
            joinedload(Appointment.client),
        )
        .where(Appointment.id == appointment_id)
    )


def book(
    db: Session,
    client: User,
    data: AppointmentCreate,
) -> Appointment | None:
    """Mijoz uchun navbat band qiladi (§8.3: `FOR UPDATE` + partial unique index, BR-1, BR-6..9, BR-12).

    Xizmat topilmasa `None` qaytaradi (router `404` qaytarishi uchun).
    """
    # 1. Xizmat mavjudligi va faolligi (BR-9)
    service = db.scalar(select(Service).where(Service.id == data.service_id))
    if service is None:
        return None
    if not service.is_active:
        raise BusinessError(
            "service_inactive",
            "Bu xizmat hozir mavjud emas.",
            400,
        )

    # 2. Slotni row-level lock bilan olish (BR-1, 1-qavat himoya)
    slot = db.scalar(
        select(TimeSlot).where(TimeSlot.id == data.time_slot_id).with_for_update()
    )
    if slot is None:
        raise BusinessError("slot_not_found", "Vaqt topilmadi.", 404)

    # 3. Xizmat va slot bitta provider’ga tegishli (BR-7)
    if slot.provider_id != service.provider_id:
        raise BusinessError(
            "slot_service_mismatch",
            "Xizmat va vaqt bitta ustaga tegishli emas.",
            400,
        )

    # 4. Slot kelajakda bo‘lishi shart (BR-6)
    if slot.start_at <= get_utc_now():
        raise BusinessError(
            "slot_in_past",
            "O‘tgan vaqtni band qilib bo‘lmaydi.",
            400,
        )

    # 5. Slot bo‘sh (`available`) bo‘lishi shart (BR-1)
    if slot.status != SlotStatus.AVAILABLE:
        raise BusinessError(
            "slot_not_available",
            "Bu vaqt allaqachon band qilingan.",
            409,
        )

    # 6. Xizmat davomiyligi slotga sig‘ishi shart (BR-8)
    if (slot.end_at - slot.start_at) < timedelta(minutes=service.duration_minutes):
        raise BusinessError(
            "service_too_long",
            "Xizmat davomiyligi tanlangan vaqtga sig‘maydi.",
            400,
        )

    # 7. Navbat yaratish (BR-12: narx va xizmat nomi nusxalanadi) + slotni band qilish
    appointment = Appointment(
        client_id=client.id,
        provider_id=service.provider_id,
        service_id=service.id,
        time_slot_id=slot.id,
        service_name=service.name,
        price=service.price,
        status=AppointmentStatus.PENDING,
        note=data.note,
    )
    slot.status = SlotStatus.BOOKED
    db.add(appointment)

    # 8. COMMIT + partial unique index (BR-1, 2-qavat himoya)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessError(
            "slot_not_available",
            "Bu vaqt allaqachon band qilingan.",
            409,
        ) from exc

    return _load_appointment(db, appointment.id)


def confirm(
    db: Session,
    provider: ServiceProvider,
    appointment_id: int,
) -> Appointment | None:
    """Provider o‘zining `pending` navbatini `confirmed` holatiga o‘tkazadi (BR-2, BR-11)."""
    appointment = db.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.provider_id == provider.id,
        )
        .with_for_update()
    )
    if appointment is None:
        return None

    _ensure_transition(appointment.status, AppointmentStatus.CONFIRMED)

    slot = db.scalar(
        select(TimeSlot).where(
            TimeSlot.id == appointment.time_slot_id,
            TimeSlot.provider_id == provider.id,
        )
    )
    now = get_utc_now()
    if slot is not None and slot.start_at <= now:
        raise BusinessError(
            "appointment_started",
            "Boshlangan uchrashuvni tasdiqlab bo‘lmaydi.",
            400,
        )

    appointment.status = AppointmentStatus.CONFIRMED
    appointment.confirmed_at = now
    db.commit()
    return _load_appointment(db, appointment.id)


def _cancel_appointment(
    db: Session,
    appointment: Appointment,
    cancelled_by: CancelledBy,
    reason: str | None,
) -> Appointment | None:
    """Navbatni tarixda saqlagan holda bekor qiladi (BR-5) va kelajak slotni bo‘shatadi (BR-10)."""
    _ensure_transition(appointment.status, AppointmentStatus.CANCELLED)

    slot = db.scalar(
        select(TimeSlot).where(TimeSlot.id == appointment.time_slot_id).with_for_update()
    )
    now = get_utc_now()
    if slot is not None and slot.start_at <= now:
        raise BusinessError(
            "appointment_started",
            "Boshlangan uchrashuvni bekor qilib bo‘lmaydi.",
            400,
        )

    appointment.status = AppointmentStatus.CANCELLED
    appointment.cancelled_by = cancelled_by
    appointment.cancel_reason = reason
    appointment.cancelled_at = now

    if slot is not None and slot.start_at > now:
        slot.status = SlotStatus.AVAILABLE

    db.commit()
    return _load_appointment(db, appointment.id)


def cancel_by_client(
    db: Session,
    client: User,
    appointment_id: int,
    reason: str | None = None,
) -> Appointment | None:
    """Mijoz faqat o‘z navbatini bekor qiladi (BR-3, BR-5, BR-10, BR-11)."""
    appointment = db.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.client_id == client.id,
        )
        .with_for_update()
    )
    if appointment is None:
        return None
    return _cancel_appointment(db, appointment, CancelledBy.CLIENT, reason)


def cancel_by_provider(
    db: Session,
    provider: ServiceProvider,
    appointment_id: int,
    reason: str,
) -> Appointment | None:
    """Provider faqat o‘z navbatini majburiy sabab bilan bekor qiladi (BR-2, BR-5, BR-10, BR-11)."""
    appointment = db.scalar(
        select(Appointment)
        .where(
            Appointment.id == appointment_id,
            Appointment.provider_id == provider.id,
        )
        .with_for_update()
    )
    if appointment is None:
        return None
    return _cancel_appointment(db, appointment, CancelledBy.PROVIDER, reason)


def list_client_appointments(
    db: Session,
    client: User,
    appt_status: AppointmentStatus | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[Appointment], int]:
    """Mijozning barcha o‘z navbatlari tarixini (bekor qilinganlar bilan) sahifalab qaytaradi (BR-3, BR-5)."""
    base_stmt = select(Appointment).where(Appointment.client_id == client.id)
    if appt_status is not None:
        base_stmt = base_stmt.where(Appointment.status == appt_status)

    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0
    items = list(
        db.scalars(
            base_stmt.options(
                joinedload(Appointment.provider),
                joinedload(Appointment.time_slot),
            )
            .order_by(Appointment.created_at.desc(), Appointment.id.desc())
            .offset((page - 1) * size)
            .limit(size)
        ).all()
    )
    return items, total


def get_client_appointment(
    db: Session,
    client: User,
    appointment_id: int,
) -> Appointment | None:
    """Mijozning bitta o‘z navbatini qaytaradi; begona yoki topilmasa `None` (BR-3)."""
    return db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.provider),
            joinedload(Appointment.time_slot),
        )
        .where(
            Appointment.id == appointment_id,
            Appointment.client_id == client.id,
        )
    )


def list_provider_appointments(
    db: Session,
    provider: ServiceProvider,
    appt_status: AppointmentStatus | None = None,
    target_date: date | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[Appointment], int]:
    """Provider’ning o‘z navbatlarini status va sana bo‘yicha sahifalab qaytaradi (BR-2)."""
    base_stmt = (
        select(Appointment)
        .join(TimeSlot, Appointment.time_slot_id == TimeSlot.id)
        .where(Appointment.provider_id == provider.id)
    )
    if appt_status is not None:
        base_stmt = base_stmt.where(Appointment.status == appt_status)

    if target_date is not None:
        tz = get_timezone()
        day_start = datetime.combine(target_date, time.min, tzinfo=tz)
        day_end = datetime.combine(target_date + timedelta(days=1), time.min, tzinfo=tz)
        base_stmt = base_stmt.where(
            TimeSlot.start_at >= day_start,
            TimeSlot.start_at < day_end,
        )

    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0
    items = list(
        db.scalars(
            base_stmt.options(
                joinedload(Appointment.provider),
                joinedload(Appointment.time_slot),
                joinedload(Appointment.client),
            )
            .order_by(TimeSlot.start_at.asc(), Appointment.id.asc())
            .offset((page - 1) * size)
            .limit(size)
        ).all()
    )
    return items, total
