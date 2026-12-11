"""add working_hours table

Revision ID: 8a23a4616e11
Revises: 48523e4d066c
Create Date: 2026-12-11 12:13:36.056814

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8a23a4616e11"
down_revision: str | Sequence[str] | None = "48523e4d066c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """`working_hours` jadvalini yaratadi."""
    op.create_table(
        "working_hours",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("weekday", sa.SmallInteger(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=True),
        sa.Column("end_time", sa.Time(), nullable=True),
        sa.Column("is_day_off", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.CheckConstraint(
            "weekday >= 0 AND weekday <= 6",
            name="ck_working_hours_weekday_range",
        ),
        sa.ForeignKeyConstraint(["provider_id"], ["service_providers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_id", "weekday", name="uq_working_hours_provider_weekday"),
    )
    op.create_index(
        op.f("ix_working_hours_provider_id"),
        "working_hours",
        ["provider_id"],
        unique=False,
    )


def downgrade() -> None:
    """`working_hours` jadvalini o‘chiradi."""
    op.drop_index(op.f("ix_working_hours_provider_id"), table_name="working_hours")
    op.drop_table("working_hours")
