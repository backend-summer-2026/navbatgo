"""Telegram hisobini bog‘lash (`/api/v1/telegram`) endpointlari (§15.2)."""

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.telegram import (
    TelegramConfirmRequest,
    TelegramConfirmResponse,
    TelegramLinkResponse,
)

router = APIRouter(prefix="/telegram", tags=["Telegram"])


@router.post(
    "/link",
    response_model=TelegramLinkResponse,
    summary="Telegram botni bog‘lash havolasi",
    description="Bir martalik tasodifiy token yaratib, Telegram bot deep-link havolasini qaytaradi.",
    responses={
        401: {"description": "Avtorizatsiya talab qilinadi."},
    },
)
def create_telegram_link(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TelegramLinkResponse:
    """Joriy foydalanuvchi uchun Telegram bog‘lash tokeni va havolasini yaratadi."""
    token = secrets.token_urlsafe(16)
    current_user.telegram_link_token = token
    db.commit()

    bot_username = settings.TELEGRAM_BOT_USERNAME.lstrip("@")
    return TelegramLinkResponse(link=f"https://t.me/{bot_username}?start={token}")


@router.post(
    "/confirm",
    response_model=TelegramConfirmResponse,
    summary="Telegram hisobini tasdiqlash (faqat bot)",
    description="Bot `X-Bot-Secret` header’i bilan token va `chat_id` yuboradi; hisob bog‘lanib token o‘chiriladi.",
    responses={
        403: {"description": "`X-Bot-Secret` kaliti noto‘g‘ri yoki yuborilmagan."},
        404: {"description": "Bog‘lash tokeni topilmadi."},
        409: {"description": "Bu Telegram hisobi boshqa foydalanuvchiga bog‘langan."},
    },
)
def confirm_telegram_link(
    data: TelegramConfirmRequest,
    db: Annotated[Session, Depends(get_db)],
    x_bot_secret: Annotated[str | None, Header(alias="X-Bot-Secret")] = None,
) -> TelegramConfirmResponse:
    """Bot so‘rovini `X-Bot-Secret` orqali tekshiradi va foydalanuvchiga `telegram_chat_id` ni bog‘laydi."""
    if (
        not settings.BOT_API_SECRET
        or x_bot_secret is None
        or not secrets.compare_digest(x_bot_secret, settings.BOT_API_SECRET)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bot maxfiy kaliti noto‘g‘ri.",
        )

    user = db.scalar(select(User).where(User.telegram_link_token == data.token))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bog‘lash tokeni topilmadi.",
        )

    user.telegram_chat_id = data.chat_id
    user.telegram_link_token = None
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu Telegram hisobi boshqa foydalanuvchiga bog‘langan.",
        ) from exc

    return TelegramConfirmResponse(status="ok")
