"""Tasdiqlangan navbatlar uchun T4 eslatmalar yuboruvchi cron skripti (`python -m app.jobs.send_reminders`)."""

import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.time import get_utc_now
from app.models.appointment import Appointment, AppointmentStatus
from app.models.time_slot import TimeSlot
from app.notifications import telegram as telegram_notifications
from app.notifications.messages import format_appointment_reminder

logger = logging.getLogger(__name__)


def _process_reminders(db: Session) -> int:
    """Berilgan sessiya orqali muddati yetgan `confirmed` navbatlarga T4 eslatma yuboradi."""
    now = get_utc_now()
    minutes_before = settings.REMINDER_MINUTES_BEFORE
    deadline = now + timedelta(minutes=minutes_before)

    appointments = list(
        db.scalars(
            select(Appointment)
            .join(TimeSlot, Appointment.time_slot_id == TimeSlot.id)
            .options(
                joinedload(Appointment.client),
                joinedload(Appointment.provider),
                joinedload(Appointment.time_slot),
            )
            .where(
                Appointment.status == AppointmentStatus.CONFIRMED,
                Appointment.reminder_sent.is_(False),
                TimeSlot.start_at > now,
                TimeSlot.start_at <= deadline,
            )
            .order_by(TimeSlot.start_at.asc())
        ).all()
    )

    sent_count = 0
    for appointment in appointments:
        chat_id = appointment.client.telegram_chat_id
        if chat_id is None:
            continue

        text = format_appointment_reminder(
            business_name=appointment.provider.business_name,
            service_name=appointment.service_name,
            start_at=appointment.time_slot.start_at,
            address=appointment.provider.address,
            minutes_before=minutes_before,
            reference_now=now,
        )
        if telegram_notifications.send_message(chat_id, text):
            appointment.reminder_sent = True
            db.commit()
            sent_count += 1

    logger.info("Reminders job finished: sent=%d", sent_count)
    return sent_count


def send_due_reminders(db: Session | None = None) -> int:
    """Eslatma yuborish jarayonini ishga tushiradi (cron yoki test sessiyasi bilan)."""
    if db is not None:
        return _process_reminders(db)
    with SessionLocal() as session:
        return _process_reminders(session)


def main() -> None:
    """Cron orqali chaqiriladigan asosiy kirish nuqtasi."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    send_due_reminders()


if __name__ == "__main__":
    main()
