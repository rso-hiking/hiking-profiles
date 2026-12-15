"""Pydantic models for the HTTP API. They define the JSON shape and become the OpenAPI docs (R5)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from app.domain.entities import (
    CompletedHike,
    Difficulty,
    ExperienceLevel,
    FitnessLevel,
    Profile,
    WishlistItem,
)


class CamelModel(BaseModel):
    """Python attributes stay snake_case; JSON uses camelCase (max_daily_hours -> maxDailyHours)."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ErrorResponse(CamelModel):
    """Every error the API returns on purpose has this shape."""

    code: str = Field(
        description="Stable machine-readable code", examples=["PROFILE_NOT_FOUND"]
    )
    message: str = Field(
        description="Human-readable explanation", examples=["No profile yet."]
    )


# ---- profile ----
class ProfileIn(CamelModel):
    """The whole profile (PUT replaces it). The user id comes from the request, not the body."""

    display_name: str = Field(min_length=1, max_length=100, examples=["Ana"])
    fitness: FitnessLevel = Field(description="Self-assessed fitness")
    experience: ExperienceLevel = Field(description="Mountain experience")
    max_daily_hours: float | None = Field(
        default=None,
        gt=0,
        le=24,
        description="Most hours of walking per day",
        examples=[6],
    )
    preferred_difficulty: Difficulty | None = None
    gear: list[str] = Field(
        default_factory=list,
        max_length=50,
        description="Gear the hiker owns (free text; trimmed, duplicates removed)",
        examples=[["headlamp", "hiking poles"]],
    )


class ProfileOut(ProfileIn):
    user_id: str = Field(examples=["ana"])

    @classmethod
    def from_entity(cls, p: Profile) -> "ProfileOut":
        return cls(
            user_id=p.user_id,
            display_name=p.display_name,
            fitness=p.fitness,
            experience=p.experience,
            max_daily_hours=p.max_daily_hours,
            preferred_difficulty=p.preferred_difficulty,
            gear=list(p.gear),
        )


# ---- wishlist ----
class WishlistItemOut(CamelModel):
    trail_id: UUID = Field(description="Id of the trail in the catalog service")
    added_at: datetime

    @classmethod
    def from_entity(cls, item: WishlistItem) -> "WishlistItemOut":
        return cls(trail_id=item.trail_id, added_at=item.added_at)


# ---- completed hikes ----
class CompletedHikeIn(CamelModel):
    trail_id: UUID = Field(description="Id of the trail in the catalog service")
    hiked_on: date = Field(
        description="Day of the hike (not in the future)", examples=["2026-11-28"]
    )
    duration_min: int = Field(
        gt=0, le=1440, description="Actual walking time", examples=[195]
    )
    note: str | None = Field(
        default=None, max_length=1000, examples=["Icy near the top."]
    )


class CompletedHikeOut(CompletedHikeIn):
    id: UUID
    created_at: datetime

    @classmethod
    def from_entity(cls, h: CompletedHike) -> "CompletedHikeOut":
        return cls(
            id=h.id,
            trail_id=h.trail_id,
            hiked_on=h.hiked_on,
            duration_min=h.duration_min,
            note=h.note,
            created_at=h.created_at,
        )
