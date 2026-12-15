"""Database tables of the profiles service (SQLAlchemy ORM models).

These classes describe the *database* shape. They are not the domain entities: the repository
translates rows into domain objects, so the domain never sees SQL. Alembic compares these
models with the real database to generate migrations.

trail_id columns hold the catalog's trail ids. There is deliberately NO foreign key to a trails
table: trails live in another service's database, which we never touch (database per service).
"""

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Parent class of all tables; `Base.metadata` is the list of tables Alembic knows about."""


class ProfileRow(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint(
            "fitness IN ('low', 'moderate', 'high')", name="ck_profiles_fitness"
        ),
        CheckConstraint(
            "experience IN ('beginner', 'intermediate', 'expert')",
            name="ck_profiles_experience",
        ),
        CheckConstraint(
            "preferred_difficulty IN ('easy', 'moderate', 'hard')",
            name="ck_profiles_preferred_difficulty",
        ),
        CheckConstraint(
            "max_daily_hours > 0 AND max_daily_hours <= 24",
            name="ck_profiles_max_daily_hours",
        ),
    )

    # The identity provider's user id (Keycloak "sub"); one profile per user.
    user_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(100))
    fitness: Mapped[str] = mapped_column(String(20))
    experience: Mapped[str] = mapped_column(String(20))
    max_daily_hours: Mapped[float | None]
    preferred_difficulty: Mapped[str | None] = mapped_column(String(20))
    # A PostgreSQL array of text: the gear list is always read and written as a whole.
    gear: Mapped[list[str]] = mapped_column(ARRAY(String(100)), server_default="{}")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class WishlistRow(Base):
    __tablename__ = "wishlist"

    # Composite primary key: a trail is on a user's wishlist at most once.
    user_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    trail_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class CompletedHikeRow(Base):
    __tablename__ = "completed_hikes"
    __table_args__ = (
        CheckConstraint(
            "duration_min > 0 AND duration_min <= 1440",
            name="ck_completed_hikes_duration_min",
        ),
        # "All hikes of this user, newest first" is the only query we run.
        Index("ix_completed_hikes_user_id_hiked_on", "user_id", "hiked_on"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(100))
    trail_id: Mapped[uuid.UUID]
    hiked_on: Mapped[date] = mapped_column(Date)
    duration_min: Mapped[int]
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
