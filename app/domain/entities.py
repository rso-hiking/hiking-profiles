"""Core business objects of the profiles service. Pure Python: no FastAPI, Pydantic or SQL here.

A "user id" is an opaque string. For now the UI sends it in the X-User-Id header; from Phase 3
it is the `sub` claim of the Keycloak token. The profiles service never stores passwords:
identity belongs to Keycloak, the hiking-related data about a person belongs here.

Trail ids are the catalog's trail ids. We store them as plain UUIDs and never read the
catalog's database (database per service): the catalog stays the owner of trail data.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID


class FitnessLevel(StrEnum):
    """How fit the hiker says they are. Used by the planner to scale walking times."""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class ExperienceLevel(StrEnum):
    """How much mountain experience the hiker has (separate from fitness: a fit beginner
    should still not get a via ferrata)."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    EXPERT = "expert"


class Difficulty(StrEnum):
    """Same values as the catalog's trail difficulty."""

    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"


@dataclass(frozen=True)
class Profile:
    user_id: str
    display_name: str
    fitness: FitnessLevel = FitnessLevel.MODERATE
    experience: ExperienceLevel = ExperienceLevel.BEGINNER
    # The most hours of walking per day the hiker wants; None = no preference.
    max_daily_hours: float | None = None
    preferred_difficulty: Difficulty | None = None
    # Free-text gear list ("headlamp", "crampons", ...). A tuple, so the frozen
    # dataclass really is immutable.
    gear: tuple[str, ...] = ()


@dataclass(frozen=True)
class WishlistItem:
    user_id: str
    trail_id: UUID
    added_at: datetime


@dataclass(frozen=True)
class CompletedHike:
    id: UUID
    user_id: str
    trail_id: UUID
    hiked_on: date
    # How long the walk actually took. Compared with the trail's estimate, this tells the
    # planner how fast this hiker really is.
    duration_min: int
    note: str | None = None
    created_at: datetime = field(default_factory=datetime.now)
