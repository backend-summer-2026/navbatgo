"""Timezone-aware vaqt bilan ishlash uchun markaziy yordamchi funksiyalar."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.core.config import settings


def get_timezone() -> ZoneInfo:
    """Sozlamalarda ko‘rsatilgan lokal timezone obyektini qaytaradi."""
    return ZoneInfo(settings.TIMEZONE)


def get_utc_now() -> datetime:
    """Hozirgi vaqtni UTC (timezone-aware) ko‘rinishida qaytaradi."""
    return datetime.now(UTC)


def get_local_now() -> datetime:
    """Hozirgi vaqtni loyiha lokal vaqt mintaqasida (masalan, Asia/Tashkent) qaytaradi."""
    return datetime.now(get_timezone())
