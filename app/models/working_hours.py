"""Haftalik ish vaqti (`WorkingHours`) SQLAlchemy ORM modeli."""

from __future__ import annotations

from datetime import time
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    SmallInteger,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.provider import ServiceProvider


class WorkingHours(Base):
    """Provider’ning haftalik ish vaqti shabloni jadvali (`working_hours`)."""

    __tablename__ = "working_hours"
    __table_args__ = (
        UniqueConstraint("provider_id", "weekday", name="uq_working_hours_provider_weekday"),
        CheckConstraint("weekday >= 0 AND weekday <= 6", name="ck_working_hours_weekday_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    provider_id: Mapped[int] = mapped_column(
        ForeignKey("service_providers.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    weekday: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    end_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    is_day_off: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )

    provider: Mapped[ServiceProvider] = relationship(back_populates="working_hours")
