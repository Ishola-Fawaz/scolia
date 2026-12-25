"""Application factory. Run with: uvicorn app.main:app --reload"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app import models, worker  # noqa: F401  (importing models registers every table)
from app.core import health
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import add_request_logging, configure_logging
from app.core.web import SecurityHeaders, mount_web_app
from app.modules.accounts.router import router as accounts_router
from app.modules.auth.router import router as auth_router
from app.modules.communities.router import router as communities_router
from app.modules.copyright.router import router as copyright_router
from app.modules.follows.router import router as follows_router
from app.modules.moderation.router import router as moderation_router
from app.modules.notifications.router import router as notifications_router
from app.modules.posts.router import router as posts_router
from app.modules.profiles.router import router as profiles_router
from app.modules.questions.router import router as questions_router
from app.modules.resources.router import router as resources_router
from app.modules.search.router import router as search_router

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # With WORKER=thread, background jobs run in this process (docs/adr/0002).
    in_process = get_settings().worker == "thread"
    if in_process:
        worker.start_thread()
    yield
    if in_process:
        worker.stop_thread()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="Scolia API",
        version="0.1.0",
        docs_url=f"{API_PREFIX}/docs" if settings.show_docs else None,
        openapi_url=f"{API_PREFIX}/openapi.json" if settings.show_docs else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    add_request_logging(app)
    app.add_middleware(
        SecurityHeaders,
        hsts=settings.secure_cookies,
        noindex=settings.environment == "staging",
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )
    register_exception_handlers(app)

    api = APIRouter(prefix=API_PREFIX)
    api.include_router(health.router)
    api.include_router(auth_router)
    api.include_router(accounts_router)
    api.include_router(profiles_router)
    api.include_router(follows_router)
    api.include_router(posts_router)
    api.include_router(communities_router)
    api.include_router(questions_router)
    api.include_router(resources_router)
    api.include_router(search_router)
    api.include_router(moderation_router)
    api.include_router(copyright_router)
    api.include_router(notifications_router)
    # Include each new module's router here.
    app.include_router(api)
    # Last, so API routes always win over the app's pages.
    mount_web_app(app, settings, API_PREFIX)
    return app


app = create_app()
