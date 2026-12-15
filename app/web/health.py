"""Health endpoints for Kubernetes probes (R11).

live:  "is the process alive?"  No dependency checks, otherwise a short database outage would
       make Kubernetes restart every pod, which doesn't fix the database.
ready: "may this pod get traffic?"  Checks the database; while it fails, the Service stops
       sending requests to this pod, but nothing is restarted.
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get("/health/live", summary="Liveness probe")
def health_live() -> dict[str, str]:
    """Returns 200 while the process is running."""
    return {"status": "ok"}


@router.get(
    "/health/ready",
    summary="Readiness probe",
    responses={503: {"description": "The database is not reachable"}},
)
def health_ready(request: Request) -> JSONResponse:
    """Returns 200 when the database answers, 503 otherwise."""
    if request.app.state.repository.is_available():
        return JSONResponse({"status": "ok", "checks": {"database": "ok"}})
    return JSONResponse(
        status_code=503,
        content={"status": "unavailable", "checks": {"database": "down"}},
    )
