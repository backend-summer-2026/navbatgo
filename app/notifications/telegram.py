"""Telegram Bot API orqali xabarnoma yuboruvchi va `BackgroundTasks` funksiyalari (§15.4)."""

import logging

import httpx
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.appointment import Appointment
from app.models.provider import ServiceProvider
from app.notifications.messages import (
    format_appointment_cancelled,
    format_appointment_confirmed,
    format_new_appointment,
)

logger = logging.getLogger(__name__)


def send_message(chat_id: int, text: str) -> bool:
    """Telegram Bot API (`sendMessage`) ga xabar yuboradi; xatoda exception tashlamaydi."""
    if not settings.TELEGRAM_BOT_TOKEN:
        logger.warning("Telegram sendMessage skipped: TELEGRAM_BOT_TOKEN is not configured")
        return False

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        response = httpx.post(
            url,
            json={"chat_id": chat_id, "text": text},
            timeout=10.0,
        )
        response.raise_for_status()
        return True
    except (httpx.HTTPError, OSError, RuntimeError) as exc:
        logger.warning("Telegram sendMessage failed: chat_id=%s, error=%s", chat_id, exc)
        return False


def _load_appointment(db: Session, appointment_id: int) -> Appointment | None:
    """Xabarnoma uchun navbatni mijoz, slot va provider foydalanuvchisi bilan yuklaydi."""
    return db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.client),
            joinedload(Appointment.time_slot),
            joinedload(Appointment.provider).joinedload(ServiceProvider.user),
        )
        .where(Appointment.id == appointment_id)
    )


def notify_new_appointment(appointment_id: int) -> None:
    """T1: Yangi navbat yaratilganda provider’ga Telegram xabari yuboradi."""
    try:
        with SessionLocal() as db:
            appointment = _load_appointment(db, appointment_id)
            if appointment is None:
                return
            chat_id = appointment.provider.user.telegram_chat_id
            if chat_id is None:
                return

            text = format_new_appointment(
                client_name=appointment.client.full_name,
                client_phone=appointment.client.phone_number,
                service_name=appointment.service_name,
                price=appointment.price,
                start_at=appointment.time_slot.start_at,
                end_at=appointment.time_slot.end_at,
                note=appointment.note,
            )
        send_message(chat_id, text)
    except (SQLAlchemyError, httpx.HTTPError, OSError, RuntimeError) as exc:
        logger.error(
            "Telegram T1 notification failed: appointment_id=%s, error=%s",
            appointment_id,
            exc,
        )


def notify_appointment_confirmed(appointment_id: int) -> None:
    """T2: Navbat tasdiqlanganda mijozga Telegram xabari yuboradi."""
    try:
        with SessionLocal() as db:
            appointment = _load_appointment(db, appointment_id)
            if appointment is None:
                return
            chat_id = appointment.client.telegram_chat_id
            if chat_id is None:
                return

            text = format_appointment_confirmed(
                business_name=appointment.provider.business_name,
                service_name=appointment.service_name,
                price=appointment.price,
                start_at=appointment.time_slot.start_at,
                address=appointment.provider.address,
                provider_phone=appointment.provider.phone_number,
            )
        send_message(chat_id, text)
    except (SQLAlchemyError, httpx.HTTPError, OSError, RuntimeError) as exc:
        logger.error(
            "Telegram T2 notification failed: appointment_id=%s, error=%s",
            appointment_id,
            exc,
        )


def notify_appointment_cancelled(appointment_id: int, cancelled_by: str) -> None:
    """T3: Navbat bekor qilinganda qarshi tomonga Telegram xabari yuboradi."""
    try:
        with SessionLocal() as db:
            appointment = _load_appointment(db, appointment_id)
            if appointment is None:
                return

            chat_id = (
                appointment.provider.user.telegram_chat_id
                if cancelled_by == "client"
                else appointment.client.telegram_chat_id
            )
            if chat_id is None:
                return

            text = format_appointment_cancelled(
                cancelled_by=cancelled_by,
                business_name=appointment.provider.business_name,
                client_name=appointment.client.full_name,
                client_phone=appointment.client.phone_number,
                start_at=appointment.time_slot.start_at,
                cancel_reason=appointment.cancel_reason,
            )
        send_message(chat_id, text)
    except (SQLAlchemyError, httpx.HTTPError, OSError, RuntimeError) as exc:
        logger.error(
            "Telegram T3 notification failed: appointment_id=%s, cancelled_by=%s, error=%s",
            appointment_id,
            cancelled_by,
            exc,
        )
