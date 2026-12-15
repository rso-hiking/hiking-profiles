"""Use cases: the hiker's wishlist of trails they want to walk."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from app.domain.entities import WishlistItem
from app.domain.ports import ProfileRepository


def utc_now() -> datetime:
    return datetime.now(UTC)


class ListWishlist:
    def __init__(self, repository: ProfileRepository) -> None:
        self._repository = repository

    def execute(self, user_id: str) -> list[WishlistItem]:
        return self._repository.list_wishlist(user_id)


class AddToWishlist:
    """Idempotent: adding the same trail twice keeps one entry (PUT /me/wishlist/{trailId})."""

    def __init__(
        self, repository: ProfileRepository, now: Callable[[], datetime] = utc_now
    ) -> None:
        self._repository = repository
        self._now = now  # injected so tests can fix the time

    def execute(self, user_id: str, trail_id: UUID) -> None:
        self._repository.add_to_wishlist(
            WishlistItem(user_id=user_id, trail_id=trail_id, added_at=self._now())
        )


class RemoveFromWishlist:
    def __init__(self, repository: ProfileRepository) -> None:
        self._repository = repository

    def execute(self, user_id: str, trail_id: UUID) -> None:
        self._repository.remove_from_wishlist(user_id, trail_id)
