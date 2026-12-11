"""Ilova konfiguratsiyasi (.env o‘zgaruvchilari)."""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_postgres_url(url: str) -> str:
    """Render/bulut platformalar bergan PostgreSQL URL’ni `psycopg` v3 drayveriga moslashtiradi."""
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        return f"postgresql+psycopg://{cleaned.removeprefix('postgres://')}"
    if cleaned.startswith("postgresql://"):
        return f"postgresql+psycopg://{cleaned.removeprefix('postgresql://')}"
    return cleaned


class Settings(BaseSettings):
    """Loyihaning barcha muhit o‘zgaruvchilarini yuklaydi va tekshiradi."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_NAME: str = "NavbatGo"
    DEBUG: bool = False
    TIMEZONE: str = "Asia/Tashkent"

    # Database
    DATABASE_URL: str
    TEST_DATABASE_URL: str = ""

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_BOT_USERNAME: str = ""
    BOT_API_SECRET: str = ""
    BACKEND_API_URL: str = "http://localhost:8000/api/v1"

    # Reminders
    REMINDER_MINUTES_BEFORE: int = 120

    @field_validator("DATABASE_URL", "TEST_DATABASE_URL", mode="before")
    @classmethod
    def ensure_psycopg_driver(cls, value: object) -> object:
        """`postgres://` va `postgresql://` prefikslarini `postgresql+psycopg://` ga aylantiradi."""
        if isinstance(value, str) and value.strip():
            return normalize_postgres_url(value)
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        """Vergul bilan ajratilgan CORS manzillarini ro‘yxatga aylantiradi."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
