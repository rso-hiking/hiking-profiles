"""Use cases: read and update the hiker's profile."""

from app.domain.entities import Profile
from app.domain.errors import ProfileNotFound
from app.domain.ports import ProfileRepository


class GetProfile:
    def __init__(self, repository: ProfileRepository) -> None:
        self._repository = repository

    def execute(self, user_id: str) -> Profile:
        profile = self._repository.get_profile(user_id)
        if profile is None:
            raise ProfileNotFound(user_id)
        return profile


class UpdateProfile:
    """Create or replace the profile (PUT semantics: the request contains the whole profile)."""

    def __init__(self, repository: ProfileRepository) -> None:
        self._repository = repository

    def execute(self, profile: Profile) -> Profile:
        # Business rule: gear names are trimmed, empty ones dropped, duplicates removed
        # (keeping the user's order), so "Headlamp" and " Headlamp " don't both appear.
        seen: set[str] = set()
        gear: list[str] = []
        for item in (g.strip() for g in profile.gear):
            if item and item.lower() not in seen:
                seen.add(item.lower())
                gear.append(item)
        cleaned = Profile(
            user_id=profile.user_id,
            display_name=profile.display_name.strip(),
            fitness=profile.fitness,
            experience=profile.experience,
            max_daily_hours=profile.max_daily_hours,
            preferred_difficulty=profile.preferred_difficulty,
            gear=tuple(gear),
        )
        self._repository.save_profile(cleaned)
        return cleaned
