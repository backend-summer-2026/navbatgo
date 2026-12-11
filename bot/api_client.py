"""Telegram botdan NavbatGo backend REST API’ga so‘rov yuboruvchi klient."""

import logging

import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class BotSettings(BaseSettings):
    """Telegram bot jarayoni uchun mustaqil konfiguratsiya (DB va JWT talab qilmaydi)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    TELEGRAM_BOT_TOKEN: str = ""
    BOT_API_SECRET: str = ""
    BACKEND_API_URL: str = "http://localhost:8000/api/v1"


bot_settings = BotSettings()


async def confirm_telegram_link(token: str, chat_id: int) -> tuple[bool, int | None]:
    """Backend `POST /telegram/confirm` endpointiga bog‘lash so‘rovini yuboradi.

    Qaytaradi: `(muvaffaqiyatli_mi, http_status_kodi)`.
    """
    url = f"{bot_settings.BACKEND_API_URL.rstrip('/')}/telegram/confirm"
    headers = {"X-Bot-Secret": bot_settings.BOT_API_SECRET}
    payload = {"token": token, "chat_id": chat_id}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, headers=headers, json=payload)
        if response.status_code == 200:
            return True, 200
        logger.warning(
            "Backend telegram confirm rejected: status=%s, chat_id=%s",
            response.status_code,
            chat_id,
        )
        return False, response.status_code
    except httpx.HTTPError as exc:
        logger.warning("Backend telegram confirm failed: chat_id=%s, error=%s", chat_id, exc)
        return False, None
