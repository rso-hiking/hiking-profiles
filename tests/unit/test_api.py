"""Tests for the HTTP layer: routing, headers, status codes and JSON shape (in-process)."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.adapters.memory import InMemoryProfileRepository
from app.main import create_app

ANA = {"X-User-Id": "ana"}
BOR = {"X-User-Id": "bor"}

PROFILE = {
    "displayName": "Ana",
    "fitness": "high",
    "experience": "expert",
    "maxDailyHours": 8,
    "preferredDifficulty": "hard",
    "gear": ["headlamp"],
}


@pytest.fixture
def client():
    return TestClient(create_app(InMemoryProfileRepository()))


def test_missing_user_header_is_401(client):
    response = client.get("/me/profile")

    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHENTICATED"


def test_profile_404_before_created(client):
    response = client.get("/me/profile", headers=ANA)

    assert response.status_code == 404
    assert response.json()["code"] == "PROFILE_NOT_FOUND"


def test_put_then_get_profile_camel_case(client):
    put = client.put("/me/profile", headers=ANA, json=PROFILE)

    assert put.status_code == 200
    assert client.get("/me/profile", headers=ANA).json() == {**PROFILE, "userId": "ana"}


def test_profile_validation(client):
    bad = {**PROFILE, "fitness": "superhuman", "maxDailyHours": 30}

    assert client.put("/me/profile", headers=ANA, json=bad).status_code == 422


def test_users_dont_see_each_other(client):
    client.put("/me/profile", headers=ANA, json=PROFILE)

    assert client.get("/me/profile", headers=BOR).status_code == 404


def test_wishlist_flow(client):
    trail = str(uuid4())

    assert client.put(f"/me/wishlist/{trail}", headers=ANA).status_code == 204
    assert client.put(f"/me/wishlist/{trail}", headers=ANA).status_code == 204
    items = client.get("/me/wishlist", headers=ANA).json()
    assert [i["trailId"] for i in items] == [trail]
    assert "addedAt" in items[0]

    assert client.delete(f"/me/wishlist/{trail}", headers=ANA).status_code == 204
    assert client.get("/me/wishlist", headers=ANA).json() == []


def test_log_hike(client):
    body = {"trailId": str(uuid4()), "hikedOn": "2026-11-28", "durationMin": 195}

    created = client.post("/me/hikes", headers=ANA, json=body)

    assert created.status_code == 201
    assert created.json()["durationMin"] == 195
    assert len(client.get("/me/hikes", headers=ANA).json()) == 1


def test_hike_in_future_is_422_with_error_code(client):
    body = {"trailId": str(uuid4()), "hikedOn": "2999-01-01", "durationMin": 60}

    response = client.post("/me/hikes", headers=ANA, json=body)

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_HIKE"


def test_health(client):
    assert client.get("/health/live").json() == {"status": "ok"}
    assert client.get("/health/ready").status_code == 200


def test_ready_is_503_when_storage_down():
    class DownRepo(InMemoryProfileRepository):
        def is_available(self) -> bool:
            return False

    response = TestClient(create_app(DownRepo())).get("/health/ready")

    assert response.status_code == 503
