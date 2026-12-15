"""create profiles, wishlist and completed_hikes

Revision ID: 0001
Revises:
Create Date: 2026-12-15

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("user_id", sa.String(length=100), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("fitness", sa.String(length=20), nullable=False),
        sa.Column("experience", sa.String(length=20), nullable=False),
        sa.Column("max_daily_hours", sa.Double(), nullable=True),
        sa.Column("preferred_difficulty", sa.String(length=20), nullable=True),
        sa.Column(
            "gear",
            postgresql.ARRAY(sa.String(length=100)),
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "fitness IN ('low', 'moderate', 'high')", name="ck_profiles_fitness"
        ),
        sa.CheckConstraint(
            "experience IN ('beginner', 'intermediate', 'expert')",
            name="ck_profiles_experience",
        ),
        sa.CheckConstraint(
            "preferred_difficulty IN ('easy', 'moderate', 'hard')",
            name="ck_profiles_preferred_difficulty",
        ),
        sa.CheckConstraint(
            "max_daily_hours > 0 AND max_daily_hours <= 24",
            name="ck_profiles_max_daily_hours",
        ),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_table(
        "wishlist",
        sa.Column("user_id", sa.String(length=100), nullable=False),
        sa.Column("trail_id", sa.Uuid(), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "trail_id"),
    )
    op.create_table(
        "completed_hikes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.String(length=100), nullable=False),
        sa.Column("trail_id", sa.Uuid(), nullable=False),
        sa.Column("hiked_on", sa.Date(), nullable=False),
        sa.Column("duration_min", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "duration_min > 0 AND duration_min <= 1440",
            name="ck_completed_hikes_duration_min",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_completed_hikes_user_id_hiked_on",
        "completed_hikes",
        ["user_id", "hiked_on"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_completed_hikes_user_id_hiked_on", table_name="completed_hikes")
    op.drop_table("completed_hikes")
    op.drop_table("wishlist")
    op.drop_table("profiles")
