"""HTTP endpoints. Thin layer: parse the request, call a use case, shape the response.

All endpoints are under /me: a user only ever sees and changes their OWN data, so there is
no user id in the URL that someone could change to read another person's profile.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response, status

from app.domain.entities import Profile
from app.web.errors import Unauthenticated
from app.web.schemas import (
    CompletedHikeIn,
    CompletedHikeOut,
    ErrorResponse,
    ProfileIn,
    ProfileOut,
    WishlistItemOut,
)


def current_user(
    x_user_id: Annotated[
        str | None,
        Header(
            description=(
                "Id of the logged-in user. Set by the UI for now; from Phase 3 by the API "
                "gateway from the verified Keycloak token (sub claim)."
            ),
            examples=["ana"],
        ),
    ] = None,
) -> str:
    """Who is calling. FastAPI runs this for every route below (Depends)."""
    if not x_user_id or not x_user_id.strip():
        raise Unauthenticated("Missing X-User-Id header.")
    return x_user_id.strip()


UserId = Annotated[str, Depends(current_user)]

router = APIRouter(
    prefix="/me",
    responses={401: {"model": ErrorResponse, "description": "No X-User-Id header"}},
)


def use_case(request: Request, name: str):
    """The use case built in main.py (stored on app.state)."""
    return getattr(request.app.state, name)


# ---- profile ----
@router.get(
    "/profile",
    tags=["profile"],
    summary="Get my profile",
    responses={404: {"model": ErrorResponse, "description": "No profile yet"}},
)
def get_profile(request: Request, user_id: UserId) -> ProfileOut:
    return ProfileOut.from_entity(use_case(request, "get_profile").execute(user_id))


@router.put("/profile", tags=["profile"], summary="Create or replace my profile")
def put_profile(request: Request, user_id: UserId, body: ProfileIn) -> ProfileOut:
    profile = Profile(
        user_id=user_id,
        display_name=body.display_name,
        fitness=body.fitness,
        experience=body.experience,
        max_daily_hours=body.max_daily_hours,
        preferred_difficulty=body.preferred_difficulty,
        gear=tuple(body.gear),
    )
    return ProfileOut.from_entity(use_case(request, "update_profile").execute(profile))


# ---- wishlist ----
@router.get("/wishlist", tags=["wishlist"], summary="My wished trails, newest first")
def get_wishlist(request: Request, user_id: UserId) -> list[WishlistItemOut]:
    items = use_case(request, "list_wishlist").execute(user_id)
    return [WishlistItemOut.from_entity(i) for i in items]


@router.put(
    "/wishlist/{trail_id}",
    tags=["wishlist"],
    summary="Add a trail to my wishlist (idempotent)",
    status_code=status.HTTP_204_NO_CONTENT,
)
def add_to_wishlist(request: Request, user_id: UserId, trail_id: UUID) -> Response:
    use_case(request, "add_to_wishlist").execute(user_id, trail_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/wishlist/{trail_id}",
    tags=["wishlist"],
    summary="Remove a trail from my wishlist (idempotent)",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_from_wishlist(request: Request, user_id: UserId, trail_id: UUID) -> Response:
    use_case(request, "remove_from_wishlist").execute(user_id, trail_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- completed hikes ----
@router.get("/hikes", tags=["hikes"], summary="My completed hikes, newest first")
def get_hikes(request: Request, user_id: UserId) -> list[CompletedHikeOut]:
    hikes = use_case(request, "list_hikes").execute(user_id)
    return [CompletedHikeOut.from_entity(h) for h in hikes]


@router.post(
    "/hikes",
    tags=["hikes"],
    summary="Log a completed hike",
    status_code=status.HTTP_201_CREATED,
    responses={
        422: {
            "model": ErrorResponse,
            "description": "Hike in the future or invalid duration",
        }
    },
)
def post_hike(
    request: Request, user_id: UserId, body: CompletedHikeIn
) -> CompletedHikeOut:
    hike = use_case(request, "log_hike").execute(
        user_id=user_id,
        trail_id=body.trail_id,
        hiked_on=body.hiked_on,
        duration_min=body.duration_min,
        note=body.note,
    )
    return CompletedHikeOut.from_entity(hike)
