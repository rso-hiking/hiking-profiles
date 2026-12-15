"""Use cases with the in-memory repository: business rules only, no HTTP, no database."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from app.adapters.memory import InMemoryProfileRepository
from app.domain.entities import FitnessLevel, Profile
from app.domain.errors import InvalidHike, ProfileNotFound
from app.usecases.hikes import ListHikes, LogHike
from app.usecases.profile import GetProfile, UpdateProfile
from app.usecases.wishlist import AddToWishlist, ListWishlist, RemoveFromWishlist

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)


@pytest.fixture
def repo():
    return InMemoryProfileRepository()


def test_get_missing_profile_raises(repo):
    with pytest.raises(ProfileNotFound):
        GetProfile(repo).execute("nobody")


def test_update_profile_cleans_gear(repo):
    saved = UpdateProfile(repo).execute(
        Profile(
            user_id="ana",
            display_name=" Ana ",
            gear=(" Headlamp", "headlamp ", "", "Poles"),
        )
    )

    assert saved.display_name == "Ana"
    assert saved.gear == ("Headlamp", "Poles")
    assert GetProfile(repo).execute("ana") == saved


def test_update_profile_replaces_previous(repo):
    UpdateProfile(repo).execute(Profile(user_id="ana", display_name="Ana"))
    UpdateProfile(repo).execute(
        Profile(user_id="ana", display_name="Ana", fitness=FitnessLevel.HIGH)
    )

    assert GetProfile(repo).execute("ana").fitness == FitnessLevel.HIGH


def test_wishlist_add_is_idempotent_and_per_user(repo):
    trail = uuid4()
    add = AddToWishlist(repo, now=lambda: NOW)

    add.execute("ana", trail)
    add.execute("ana", trail)
    add.execute("bor", trail)

    assert [i.trail_id for i in ListWishlist(repo).execute("ana")] == [trail]
    assert len(ListWishlist(repo).execute("bor")) == 1


def test_wishlist_remove(repo):
    trail = uuid4()
    AddToWishlist(repo).execute("ana", trail)

    RemoveFromWishlist(repo).execute("ana", trail)
    RemoveFromWishlist(repo).execute("ana", trail)  # removing again is fine

    assert ListWishlist(repo).execute("ana") == []


def test_log_hike_and_list_newest_first(repo):
    log = LogHike(repo, now=lambda: NOW)
    log.execute("ana", uuid4(), date(2026, 11, 1), 120)
    log.execute("ana", uuid4(), date(2026, 12, 1), 90, note="  ")

    hikes = ListHikes(repo).execute("ana")

    assert [h.hiked_on for h in hikes] == [date(2026, 12, 1), date(2026, 11, 1)]
    assert hikes[0].note is None  # a blank note is stored as no note


def test_hike_in_future_is_rejected(repo):
    with pytest.raises(InvalidHike):
        LogHike(repo, now=lambda: NOW).execute("ana", uuid4(), date(2026, 12, 16), 60)


@pytest.mark.parametrize("minutes", [0, -5, 24 * 60 + 1])
def test_hike_duration_must_be_sensible(repo, minutes):
    with pytest.raises(InvalidHike):
        LogHike(repo, now=lambda: NOW).execute(
            "ana", uuid4(), date(2026, 12, 1), minutes
        )
