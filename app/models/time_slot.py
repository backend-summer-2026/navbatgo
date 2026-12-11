"""Vaqt sloti (`TimeSlot`) SQLAlchemy ORM modeli va status Enum’i."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment
    from app.models.provider import ServiceProvider


class SlotStatus(str, enum.Enum):
    """Vaqt slotining ruxsat etilgan holatlari."""

    AVAILABLE = "available"
    BOOKED = "booked"
    BLOCKED = "blocked"


class TimeSlot(Base):
    """Provider’ning aniq sanadagi vaqt oralig‘i jadvali (`time_slots`)."""

    __tablename__ = "time_slots"
    __table_args__ = (
        UniqueConstraint("provider_id", "start_at", name="uq_time_slots_provider_start"),
        CheckConstraint("end_at > start_at", name="ck_time_slots_end_after_start"),
        Index("ix_time_slots_provider_start", "provider_id", "start_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    provider_id: Mapped[int] = mapped_column(
        ForeignKey("service_providers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[SlotStatus] = mapped_column(
        Enum(
            SlotStatus,
            name="slot_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=SlotStatus.AVAILABLE,
        server_default=text("'available'"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    provider: Mapped[ServiceProvider] = relationship(back_populates="time_slots")
    appointments: Mapped[list[Appointment]] = relationship(back_populates="time_slot")
