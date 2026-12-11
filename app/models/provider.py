"""Xizmat ko‘rsatuvchi profili (`ServiceProvider`) ORM modeli va kategoriya Enum’i."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment
    from app.models.service import Service
    from app.models.time_slot import TimeSlot
    from app.models.user import User
    from app.models.working_hours import WorkingHours


class ProviderCategory(str, enum.Enum):
    """Xizmat ko‘rsatuvchi faoliyat yo‘nalishlari."""

    BARBERSHOP = "barbershop"
    REPAIR = "repair"
    TUTOR = "tutor"
    OTHER = "other"


class ServiceProvider(Base):
    """Xizmat ko‘rsatuvchi (usta/joy) profili jadvali (`service_providers`)."""

    __tablename__ = "service_providers"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    business_name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[ProviderCategory] = mapped_column(
        Enum(
            ProviderCategory,
            name="provider_category",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped[User] = relationship(back_populates="provider_profile")
    services: Mapped[list[Service]] = relationship(back_populates="provider")
    working_hours: Mapped[list[WorkingHours]] = relationship(back_populates="provider")
    time_slots: Mapped[list[TimeSlot]] = relationship(back_populates="provider")
    appointments: Mapped[list[Appointment]] = relationship(back_populates="provider")
