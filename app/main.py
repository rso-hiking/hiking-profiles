"""Profiles service entry point: the composition root.

The only place that knows which concrete adapters are used. It builds them,
injects them into the use cases and creates the FastAPI app.
"""

from fastapi import FastAPI

from app.adapters.db.repository import PostgresProfileRepository
from app.adapters.db.session import create_db_engine, create_session_factory
from app.adapters.memory import InMemoryProfileRepository
from app.config import Settings
from app.domain.ports import ProfileRepository
from app.usecases.hikes import ListHikes, LogHike
from app.usecases.profile import GetProfile, UpdateProfile
from app.usecases.wishlist import AddToWishlist, ListWishlist, RemoveFromWishlist
from app.web import health, routes
from app.web.errors import register_error_handlers


def build_repository(settings: Settings) -> ProfileRepository:
    """PostgreSQL when DATABASE_URL is set, otherwise in memory (no DB needed, data is lost on restart)."""
    if settings.database_url:
        engine = create_db_engine(settings.database_url)
        return PostgresProfileRepository(create_session_factory(engine))
    return InMemoryProfileRepository()


def create_app(repository: ProfileRepository | None = None) -> FastAPI:
    """Build the app. Tests can pass their own repository."""
    if repository is None:
        repository = build_repository(Settings())

    app = FastAPI(
        title="Profiles service",
        description=(
            "Profiles and activities of hikers: fitness, experience, gear, "
            "wishlist and the log of completed hikes."
        ),
        version="0.1.0",
    )
    app.state.repository = repository
    app.state.get_profile = GetProfile(repository)
    app.state.update_profile = UpdateProfile(repository)
    app.state.list_wishlist = ListWishlist(repository)
    app.state.add_to_wishlist = AddToWishlist(repository)
    app.state.remove_from_wishlist = RemoveFromWishlist(repository)
    app.state.list_hikes = ListHikes(repository)
    app.state.log_hike = LogHike(repository)

    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(routes.router)
    return app


app = create_app()
