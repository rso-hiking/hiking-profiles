"""In-memory ProfileRepository: for unit tests and quick local runs without a database."""

from uuid import UUID

from app.domain.entities import CompletedHike, Profile, WishlistItem
from app.domain.ports import ProfileRepository


class InMemoryProfileRepository(ProfileRepository):
    def __init__(self) -> None:
        self._profiles: dict[str, Profile] = {}
        # (user_id, trail_id) -> item: the key itself makes "add twice" a no-op.
        self._wishlist: dict[tuple[str, UUID], WishlistItem] = {}
        self._hikes: list[CompletedHike] = []

    def get_profile(self, user_id: str) -> Profile | None:
        return self._profiles.get(user_id)

    def save_profile(self, profile: Profile) -> None:
        self._profiles[profile.user_id] = profile

    def list_wishlist(self, user_id: str) -> list[WishlistItem]:
        items = [i for i in self._wishlist.values() if i.user_id == user_id]
        return sorted(items, key=lambda i: i.added_at, reverse=True)

    def add_to_wishlist(self, item: WishlistItem) -> None:
        self._wishlist.setdefault((item.user_id, item.trail_id), item)

    def remove_from_wishlist(self, user_id: str, trail_id: UUID) -> None:
        self._wishlist.pop((user_id, trail_id), None)

    def list_hikes(self, user_id: str) -> list[CompletedHike]:
        hikes = [h for h in self._hikes if h.user_id == user_id]
        return sorted(hikes, key=lambda h: (h.hiked_on, h.created_at), reverse=True)

    def add_hike(self, hike: CompletedHike) -> None:
        self._hikes.append(hike)

    def is_available(self) -> bool:
        return True
