"""PostgreSQL implementation of the ProfileRepository port."""

from uuid import UUID

from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.db.models import CompletedHikeRow, ProfileRow, WishlistRow
from app.domain.entities import (
    CompletedHike,
    Difficulty,
    ExperienceLevel,
    FitnessLevel,
    Profile,
    WishlistItem,
)
from app.domain.ports import ProfileRepository


class PostgresProfileRepository(ProfileRepository):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    # ---- profile ----
    def get_profile(self, user_id: str) -> Profile | None:
        with self._session_factory() as session:
            row = session.get(ProfileRow, user_id)
        if row is None:
            return None
        return Profile(
            user_id=row.user_id,
            display_name=row.display_name,
            fitness=FitnessLevel(row.fitness),
            experience=ExperienceLevel(row.experience),
            max_daily_hours=row.max_daily_hours,
            preferred_difficulty=(
                Difficulty(row.preferred_difficulty)
                if row.preferred_difficulty
                else None
            ),
            gear=tuple(row.gear or ()),
        )

    def save_profile(self, profile: Profile) -> None:
        columns = {
            "display_name": profile.display_name,
            "fitness": profile.fitness.value,
            "experience": profile.experience.value,
            "max_daily_hours": profile.max_daily_hours,
            "preferred_difficulty": (
                profile.preferred_difficulty.value
                if profile.preferred_difficulty
                else None
            ),
            "gear": list(profile.gear),
        }
        # INSERT ... ON CONFLICT (user_id) DO UPDATE: one statement, no "read then write" race.
        stmt = (
            insert(ProfileRow)
            .values(user_id=profile.user_id, **columns)
            .on_conflict_do_update(
                index_elements=[ProfileRow.user_id],
                set_={**columns, "updated_at": func.now()},
            )
        )
        with self._session_factory.begin() as session:
            session.execute(stmt)

    # ---- wishlist ----
    def list_wishlist(self, user_id: str) -> list[WishlistItem]:
        stmt = (
            select(WishlistRow)
            .where(WishlistRow.user_id == user_id)
            .order_by(WishlistRow.added_at.desc())
        )
        with self._session_factory() as session:
            rows = session.scalars(stmt).all()
        return [
            WishlistItem(user_id=r.user_id, trail_id=r.trail_id, added_at=r.added_at)
            for r in rows
        ]

    def add_to_wishlist(self, item: WishlistItem) -> None:
        # ON CONFLICT DO NOTHING: already wished = nothing to do (idempotent PUT).
        stmt = (
            insert(WishlistRow)
            .values(
                user_id=item.user_id, trail_id=item.trail_id, added_at=item.added_at
            )
            .on_conflict_do_nothing()
        )
        with self._session_factory.begin() as session:
            session.execute(stmt)

    def remove_from_wishlist(self, user_id: str, trail_id: UUID) -> None:
        stmt = delete(WishlistRow).where(
            WishlistRow.user_id == user_id, WishlistRow.trail_id == trail_id
        )
        with self._session_factory.begin() as session:
            session.execute(stmt)

    # ---- completed hikes ----
    def list_hikes(self, user_id: str) -> list[CompletedHike]:
        stmt = (
            select(CompletedHikeRow)
            .where(CompletedHikeRow.user_id == user_id)
            .order_by(
                CompletedHikeRow.hiked_on.desc(), CompletedHikeRow.created_at.desc()
            )
        )
        with self._session_factory() as session:
            rows = session.scalars(stmt).all()
        return [
            CompletedHike(
                id=r.id,
                user_id=r.user_id,
                trail_id=r.trail_id,
                hiked_on=r.hiked_on,
                duration_min=r.duration_min,
                note=r.note,
                created_at=r.created_at,
            )
            for r in rows
        ]

    def add_hike(self, hike: CompletedHike) -> None:
        with self._session_factory.begin() as session:
            session.add(
                CompletedHikeRow(
                    id=hike.id,
                    user_id=hike.user_id,
                    trail_id=hike.trail_id,
                    hiked_on=hike.hiked_on,
                    duration_min=hike.duration_min,
                    note=hike.note,
                    created_at=hike.created_at,
                )
            )

    # ---- health ----
    def is_available(self) -> bool:
        try:
            with self._session_factory() as session:
                session.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False
