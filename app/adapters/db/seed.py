"""Load demo profiles from a JSON file into the database.

Idempotent: running it twice gives the same result as running it once (profiles are upserted
by user id). Only profiles are seeded, not wishlists or hikes: those point at catalog trail ids,
which differ between databases (the catalog generates them on import).

Usage:  uv run python -m app.adapters.db.seed [path]     (default: seed/profiles.json)
"""

import json
import sys
from pathlib import Path

from app.adapters.db.repository import PostgresProfileRepository
from app.adapters.db.session import create_db_engine, create_session_factory
from app.config import Settings
from app.domain.entities import Difficulty, ExperienceLevel, FitnessLevel, Profile

DEFAULT_PATH = Path("seed/profiles.json")


def read_profiles(path: Path) -> list[Profile]:
    """Parse the seed file. Enum constructors fail loudly on a typo like "hgih"."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        Profile(
            user_id=p["userId"],
            display_name=p["displayName"],
            fitness=FitnessLevel(p["fitness"]),
            experience=ExperienceLevel(p["experience"]),
            max_daily_hours=p.get("maxDailyHours"),
            preferred_difficulty=(
                Difficulty(p["preferredDifficulty"])
                if p.get("preferredDifficulty")
                else None
            ),
            gear=tuple(p.get("gear", [])),
        )
        for p in data["profiles"]
    ]


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    database_url = Settings().database_url
    if not database_url:
        sys.exit("DATABASE_URL is not set (see .env.example)")

    repository = PostgresProfileRepository(
        create_session_factory(create_db_engine(database_url))
    )
    profiles = read_profiles(path)
    for profile in profiles:
        repository.save_profile(profile)
    print(f"Upserted {len(profiles)} profiles from {path}")


if __name__ == "__main__":
    main()
