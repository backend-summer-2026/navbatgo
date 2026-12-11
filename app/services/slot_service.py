"""Vaqt slotlarini boshqarish (qo‘lda CRUD, kesishish BR-13, BR-14) servisi."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.core.time import get_timezone, get_utc_now
from app.models.provider import ServiceProvider
from app.models.service import Service
from app.models.time_slot import SlotStatus, TimeSlot
from app.models.working_hours import WorkingHours
from app.schemas.time_slot import (
    SlotGenerateRequest,
    SlotGenerateResponse,
    TimeSlotCreate,
    TimeSlotUpdate,
)


def list_provider_slots(
    db: Session,
    provider: ServiceProvider,
    date_from: date | None = None,
    date_to: date | None = None,
    slot_status: SlotStatus | None = None,
) -> list[TimeSlot]:
    """Provider’ning o‘z slotlarini sana oralig‘i va status bo‘yicha filtrlab qaytaradi."""
    tz = get_timezone()
    stmt = select(TimeSlot).where(TimeSlot.provider_id == provider.id)

    if date_from is not None:
        start_bound = datetime.combine(date_from, time.min, tzinfo=tz)
        stmt = stmt.where(TimeSlot.start_at >= start_bound)
    if date_to is not None:
        end_bound = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=tz)
        stmt = stmt.where(TimeSlot.start_at < end_bound)
    if slot_status is not None:
        stmt = stmt.where(TimeSlot.status == slot_status)

    stmt = stmt.order_by(TimeSlot.start_at.asc())
    return list(db.scalars(stmt).all())


def create_slot(
    db: Session,
    provider: ServiceProvider,
    data: TimeSlotCreate,
) -> TimeSlot:
    """Bitta kelajakdagi slotni kesishish tekshiruvi (BR-13) bilan qo‘lda yaratadi."""
    if data.start_at <= get_utc_now():
        raise BusinessError(
            "slot_in_past",
            "O‘tgan vaqtga slot yaratib bo‘lmaydi.",
            400,
        )

    overlapping_id = db.scalar(
        select(TimeSlot.id).where(
            TimeSlot.provider_id == provider.id,
            TimeSlot.start_at < data.end_at,
            TimeSlot.end_at > data.start_at,
        )
    )
    if overlapping_id is not None:
        raise BusinessError(
            "slot_overlap",
            "Bu vaqt mavjud slot bilan kesishadi.",
            409,
        )

    slot = TimeSlot(
        provider_id=provider.id,
        start_at=data.start_at,
        end_at=data.end_at,
        status=SlotStatus.AVAILABLE,
    )
    db.add(slot)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessError(
            "slot_overlap",
            "Bu vaqt mavjud slot bilan kesishadi.",
            409,
        ) from exc
    db.refresh(slot)
    return slot


def _get_own_slot(
    db: Session,
    provider: ServiceProvider,
    slot_id: int,
) -> TimeSlot | None:
    """Egasi bo‘yicha SQL `WHERE` filtri bilan faqat o‘z slotini topadi (BR-2)."""
    return db.scalar(
        select(TimeSlot).where(
            TimeSlot.id == slot_id,
            TimeSlot.provider_id == provider.id,
        )
    )


def update_slot_status(
    db: Session,
    provider: ServiceProvider,
    slot_id: int,
    data: TimeSlotUpdate,
) -> TimeSlot | None:
    """Slotni bloklaydi yoki blokdan chiqaradi; `booked` slot o‘zgartirilmaydi (BR-14)."""
    slot = _get_own_slot(db, provider, slot_id)
    if slot is None:
        return None

    if slot.status == SlotStatus.BOOKED:
        raise BusinessError(
            "slot_booked",
            "Band qilingan slotni o‘zgartirib bo‘lmaydi.",
            409,
        )

    slot.status = data.status
    db.commit()
    db.refresh(slot)
    return slot


def delete_slot(
    db: Session,
    provider: ServiceProvider,
    slot_id: int,
) -> bool:
    """Provider’ning o‘z slotini o‘chiradi; `booked` yoki navbati bor slot o‘chirilmaydi (BR-14)."""
    slot = _get_own_slot(db, provider, slot_id)
    if slot is None:
        return False

    if slot.status == SlotStatus.BOOKED:
        raise BusinessError(
            "slot_booked",
            "Band qilingan slotni o‘zgartirib bo‘lmaydi.",
            409,
        )

    db.delete(slot)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessError(
            "slot_booked",
            "Band qilingan yoki navbat tarixiga ega slotni o‘chirib bo‘lmaydi.",
            409,
        ) from exc
    return True


def generate_slots(
    db: Session,
    provider: ServiceProvider,
    data: SlotGenerateRequest,
) -> SlotGenerateResponse:
    """Haftalik ish vaqti asosida kelajakdagi bo‘sh slotlarni idempotent yaratadi (§7.4)."""
    wh_by_weekday = {
        wh.weekday: wh
        for wh in db.scalars(
            select(WorkingHours).where(WorkingHours.provider_id == provider.id)
        ).all()
    }

    tz = get_timezone()
    now = get_utc_now()
    step = timedelta(minutes=data.slot_minutes)
    range_start = datetime.combine(data.date_from, time.min, tzinfo=tz)
    range_end = datetime.combine(data.date_to + timedelta(days=1), time.min, tzinfo=tz)

    # Barcha mavjud slotlarni bitta DB so‘rovida yuklab olamiz (N+1 oldini olish uchun).
    existing_intervals: list[tuple[datetime, datetime]] = [
        (row[0], row[1])
        for row in db.execute(
            select(TimeSlot.start_at, TimeSlot.end_at).where(
                TimeSlot.provider_id == provider.id,
                TimeSlot.start_at < range_end,
                TimeSlot.end_at > range_start,
            )
        ).all()
    ]

    new_slots: list[TimeSlot] = []
    created = 0
    skipped = 0
    total_days = (data.date_to - data.date_from).days + 1

    for offset in range(total_days):
        day = data.date_from + timedelta(days=offset)
        wh = wh_by_weekday.get(day.weekday())
        if wh is None or wh.is_day_off or wh.start_time is None or wh.end_time is None:
            continue

        current = datetime.combine(day, wh.start_time, tzinfo=tz)
        day_end = datetime.combine(day, wh.end_time, tzinfo=tz)

        while current + step <= day_end:
            slot_end = current + step
            if current <= now or any(
                current < ex_end and slot_end > ex_start
                for ex_start, ex_end in existing_intervals
            ):
                skipped += 1
            else:
                new_slots.append(
                    TimeSlot(
                        provider_id=provider.id,
                        start_at=current,
                        end_at=slot_end,
                        status=SlotStatus.AVAILABLE,
                    )
                )
                existing_intervals.append((current, slot_end))
                created += 1
            current = slot_end

    if new_slots:
        db.add_all(new_slots)
        db.commit()

    return SlotGenerateResponse(created=created, skipped=skipped)


def list_public_slots(
    db: Session,
    provider: ServiceProvider,
    target_date: date | None = None,
    service_id: int | None = None,
) -> list[TimeSlot] | None:
    """Ochiq katalog uchun faqat bo‘sh (`available`) va kelajakdagi slotlarni qaytaradi (BR-4, BR-8)."""
    stmt = select(TimeSlot).where(
        TimeSlot.provider_id == provider.id,
        TimeSlot.status == SlotStatus.AVAILABLE,
        TimeSlot.start_at > get_utc_now(),
    )

    if target_date is not None:
        tz = get_timezone()
        day_start = datetime.combine(target_date, time.min, tzinfo=tz)
        day_end = datetime.combine(target_date + timedelta(days=1), time.min, tzinfo=tz)
        stmt = stmt.where(
            TimeSlot.start_at >= day_start,
            TimeSlot.start_at < day_end,
        )

    if service_id is not None:
        service = db.scalar(select(Service).where(Service.id == service_id))
        if service is None:
            return None
        if service.provider_id != provider.id:
            raise BusinessError(
                "slot_service_mismatch",
                "Xizmat va vaqt bitta ustaga tegishli emas.",
                400,
            )
        if not service.is_active:
            raise BusinessError(
                "service_inactive",
                "Bu xizmat hozir mavjud emas.",
                400,
            )
        stmt = stmt.where(
            (TimeSlot.end_at - TimeSlot.start_at) >= timedelta(minutes=service.duration_minutes)
        )

    stmt = stmt.order_by(TimeSlot.start_at.asc())
    return list(db.scalars(stmt).all())
