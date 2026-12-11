"""add time_slots table

Revision ID: 340118937116
Revises: 8a23a4616e11
Create Date: 2026-12-11 15:07:08.371150

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "340118937116"
down_revision: str | Sequence[str] | None = "8a23a4616e11"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """`time_slots` jadvali va `slot_status` Enum turini yaratadi."""
    op.create_table(
        "time_slots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status",
            sa.Enum("available", "booked", "blocked", name="slot_status"),
            server_default=sa.text("'available'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("end_at > start_at", name="ck_time_slots_end_after_start"),
        sa.ForeignKeyConstraint(["provider_id"], ["service_providers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_id", "start_at", name="uq_time_slots_provider_start"),
    )
    op.create_index(
        "ix_time_slots_provider_start",
        "time_slots",
        ["provider_id", "start_at"],
        unique=False,
    )


def downgrade() -> None:
    """`time_slots` jadvali va `slot_status` Enum turini o‘chiradi."""
    op.drop_index("ix_time_slots_provider_start", table_name="time_slots")
    op.drop_table("time_slots")
    sa.Enum("available", "booked", "blocked", name="slot_status").drop(
        op.get_bind(),
        checkfirst=True,
    )
