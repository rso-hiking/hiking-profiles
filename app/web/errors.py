"""Map business errors to HTTP responses with one JSON shape (ErrorResponse)."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.errors import DomainError, InvalidHike, ProfileNotFound


class Unauthenticated(Exception):
    """The request carries no user identity."""

    code = "UNAUTHENTICATED"


# Business error class -> HTTP status. Anything not listed is a 400.
STATUS_BY_ERROR: dict[type[DomainError], int] = {
    ProfileNotFound: 404,
    InvalidHike: 422,
}


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"code": code, "message": message})


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error(_: Request, exc: DomainError) -> JSONResponse:
        return _error(STATUS_BY_ERROR.get(type(exc), 400), exc.code, str(exc))

    @app.exception_handler(Unauthenticated)
    async def unauthenticated(_: Request, exc: Unauthenticated) -> JSONResponse:
        return _error(401, exc.code, str(exc))
