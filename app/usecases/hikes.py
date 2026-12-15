"""Use cases: the log of completed hikes."""

from collections.abc import Callable
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from app.domain.entities import CompletedHike
from app.domain.errors import InvalidHike
from app.domain.ports import ProfileRepository


def utc_now() -> datetime:
    return datetime.now(UTC)


class ListHikes:
    def __init__(self, repository: ProfileRepository) -> None:
        self._repository = repository

    def execute(self, user_id: str) -> list[CompletedHike]:
        return self._repository.list_hikes(user_id)


class LogHike:
    """Record that the user walked a trail on a given day and how long it took."""

    # Longer than this for one logged hike is almost certainly a typo (minutes vs hours).
    MAX_DURATION_MIN = 24 * 60

    def __init__(
        self, repository: ProfileRepository, now: Callable[[], datetime] = utc_now
    ) -> None:
        self._repository = repository
        self._now = now

    def execute(
        self,
        user_id: str,
        trail_id: UUID,
        hiked_on: date,
        duration_min: int,
        note: str | None = None,
    ) -> CompletedHike:
        now = self._now()
        if hiked_on > now.date():
            raise InvalidHike("A completed hike cannot be in the future.")
        if not 0 < duration_min <= self.MAX_DURATION_MIN:
            raise InvalidHike(
                f"Duration must be between 1 and {self.MAX_DURATION_MIN} minutes."
            )
        hike = CompletedHike(
            id=uuid4(),
            user_id=user_id,
            trail_id=trail_id,
            hiked_on=hiked_on,
            duration_min=duration_min,
            note=(note or "").strip() or None,
            created_at=now,
        )
        self._repository.add_hike(hike)
        return hike
