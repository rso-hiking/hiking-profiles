"""Ports: interfaces the use cases need. Adapters (in app/adapters) implement them."""

from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities import CompletedHike, Profile, WishlistItem


class ProfileRepository(ABC):
    """Where profiles, wishlists and completed hikes are stored (memory or PostgreSQL).

    One repository for the whole service: the three kinds of data always belong to one
    user and live in one database, so splitting them would only add ceremony.
    """

    # ---- profile ----
    @abstractmethod
    def get_profile(self, user_id: str) -> Profile | None:
        """The user's profile, or None if they never saved one."""

    @abstractmethod
    def save_profile(self, profile: Profile) -> None:
        """Insert or replace the user's profile."""

    # ---- wishlist ----
    @abstractmethod
    def list_wishlist(self, user_id: str) -> list[WishlistItem]:
        """The user's wished trails, newest first."""

    @abstractmethod
    def add_to_wishlist(self, item: WishlistItem) -> None:
        """Add a trail. Adding a trail that is already there changes nothing (idempotent)."""

    @abstractmethod
    def remove_from_wishlist(self, user_id: str, trail_id: UUID) -> None:
        """Remove a trail. Removing a trail that isn't there changes nothing (idempotent)."""

    # ---- completed hikes ----
    @abstractmethod
    def list_hikes(self, user_id: str) -> list[CompletedHike]:
        """The user's completed hikes, most recent hike first."""

    @abstractmethod
    def add_hike(self, hike: CompletedHike) -> None:
        """Store a completed hike."""

    # ---- health ----
    @abstractmethod
    def is_available(self) -> bool:
        """Can the storage be used right now? Used by the readiness probe (R11)."""
