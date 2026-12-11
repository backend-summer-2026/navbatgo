"""Foydalanuvchi (User) SQLAlchemy ORM modeli va rollar Enum’i."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment
    from app.models.provider import ServiceProvider


class UserRole(str, enum.Enum):
    """Tizimdagi ruxsat etilgan foydalanuvchi rollari."""

    CLIENT = "client"
    PROVIDER = "provider"


class User(Base):
    """Mijoz va xizmat ko‘rsatuvchilar jadvali (`users`)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger, unique=True, nullable=True)
    telegram_link_token: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    provider_profile: Mapped[ServiceProvider | None] = relationship(
        back_populates="user",
        uselist=False,
    )
    appointments: Mapped[list[Appointment]] = relationship(back_populates="client")

    @property
    def telegram_linked(self) -> bool:
        """Foydalanuvchi Telegram hisobini bog‘lagan-bog‘lamaganini qaytaradi."""
        return self.telegram_chat_id is not None
