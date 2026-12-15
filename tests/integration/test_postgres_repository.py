"""Integration tests: PostgresProfileRepository, the migration and the seed against a real PostgreSQL.

They need a separate, throwaway database (the tests empty the tables!). Skipped unless
TEST_DATABASE_URL is set, so `uv run pytest` works without Docker. See README "Tests".
"""

import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.adapters.db.repository import PostgresProfileRepository
from app.adapters.db.seed import read_profiles
from app.adapters.db.session import create_db_engine, create_session_factory
from app.domain.entities import (
    CompletedHike,
    Difficulty,
    FitnessLevel,
    Profile,
    WishlistItem,
)

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
REPO_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL, reason="set TEST_DATABASE_URL to run database tests"
)


@pytest.fixture(scope="module")
def repo():
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DATABASE_URL", TEST_DATABASE_URL)
        command.upgrade(Config(str(REPO_ROOT / "alembic.ini")), "head")
    engine = create_db_engine(TEST_DATABASE_URL)
    yield PostgresProfileRepository(create_session_factory(engine))
    engine.dispose()


@pytest.fixture(autouse=True)
def empty_tables(repo):
    with repo._session_factory.begin() as session:
        session.execute(text("TRUNCATE profiles, wishlist, completed_hikes"))


def test_profile_roundtrip_and_upsert(repo):
    profile = Profile(
        user_id="ana",
        display_name="Ana",
        fitness=FitnessLevel.HIGH,
        max_daily_hours=7.5,
        preferred_difficulty=Difficulty.HARD,
        gear=("headlamp", "helmet"),
    )
    repo.save_profile(profile)
    assert repo.get_profile("ana") == profile

    repo.save_profile(Profile(user_id="ana", display_name="Ana B."))
    assert repo.get_profile("ana").display_name == "Ana B."
    assert repo.get_profile("nobody") is None


def test_wishlist_add_twice_and_remove(repo):
    trail = uuid4()
    item = WishlistItem(user_id="ana", trail_id=trail, added_at=datetime.now(UTC))

    repo.add_to_wishlist(item)
    repo.add_to_wishlist(item)
    assert [i.trail_id for i in repo.list_wishlist("ana")] == [trail]

    repo.remove_from_wishlist("ana", trail)
    assert repo.list_wishlist("ana") == []


def test_hikes_newest_first(repo):
    now = datetime.now(UTC)
    for days_ago in (10, 1, 5):
        repo.add_hike(
            CompletedHike(
                id=uuid4(),
                user_id="ana",
                trail_id=uuid4(),
                hiked_on=date(2026, 12, 14) - timedelta(days=days_ago),
                duration_min=60,
                created_at=now,
            )
        )

    days = [h.hiked_on.day for h in repo.list_hikes("ana")]
    assert days == [13, 9, 4]


def test_seed_file_loads(repo):
    for profile in read_profiles(REPO_ROOT / "seed" / "profiles.json"):
        repo.save_profile(profile)

    assert repo.get_profile("ana").display_name == "Ana"


def test_is_available(repo):
    assert repo.is_available()
