"""Business errors. The web layer (app/web/errors.py) maps each one to an HTTP status."""


class DomainError(Exception):
    """Base class: every business error has a stable machine-readable code."""

    code = "DOMAIN_ERROR"


class ProfileNotFound(DomainError):
    code = "PROFILE_NOT_FOUND"

    def __init__(self, user_id: str) -> None:
        super().__init__(
            f"No profile for user {user_id!r} yet. Create it with PUT /me/profile."
        )


class InvalidHike(DomainError):
    """A completed hike that cannot be true (e.g. in the future)."""

    code = "INVALID_HIKE"
