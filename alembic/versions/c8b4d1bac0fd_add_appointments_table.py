"""add appointments table

Revision ID: c8b4d1bac0fd
Revises: 340118937116
Create Date: 2026-12-11 15:46:49.479398

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c8b4d1bac0fd"
down_revision: str | Sequence[str] | None = "340118937116"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """`appointments` jadvali va `uq_active_appointment_per_slot` partial unique index’ini yaratadi."""
    op.create_table(
        "appointments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("time_slot_id", sa.Integer(), nullable=False),
        sa.Column("service_name", sa.String(length=150), nullable=False),
        sa.Column("price", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("pending", "confirmed", "cancelled", "completed", name="appointment_status"),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "cancelled_by",
            sa.Enum("client", "provider", name="cancelled_by"),
            nullable=True,
        ),
        sa.Column("cancel_reason", sa.Text(), nullable=True),
        sa.Column("reminder_sent", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["client_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["provider_id"], ["service_providers.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["service_id"], ["services.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["time_slot_id"], ["time_slots.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_appointments_client_id"), "appointments", ["client_id"], unique=False)
    op.create_index(
        op.f("ix_appointments_provider_id"),
        "appointments",
        ["provider_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_appointments_service_id"),
        "appointments",
        ["service_id"],
        unique=False,
    )
    op.create_index(
        "uq_active_appointment_per_slot",
        "appointments",
        ["time_slot_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending', 'confirmed')"),
    )


def downgrade() -> None:
    """`appointments` jadvali, partial index va Enum turlarini o‘chiradi."""
    op.drop_index(
        "uq_active_appointment_per_slot",
        table_name="appointments",
        postgresql_where=sa.text("status IN ('pending', 'confirmed')"),
    )
    op.drop_index(op.f("ix_appointments_service_id"), table_name="appointments")
    op.drop_index(op.f("ix_appointments_provider_id"), table_name="appointments")
    op.drop_index(op.f("ix_appointments_client_id"), table_name="appointments")
    op.drop_table("appointments")
    sa.Enum("client", "provider", name="cancelled_by").drop(op.get_bind(), checkfirst=True)
    sa.Enum("pending", "confirmed", "cancelled", "completed", name="appointment_status").drop(
        op.get_bind(),
        checkfirst=True,
    )
