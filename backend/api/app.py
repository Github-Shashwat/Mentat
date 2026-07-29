from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.ai import ai_router
from backend.api.memory import memory_router
from backend.api.routes import health_router
from backend.api.tasks import tasks_router
from backend.api.tools import tools_router
from backend.config import get_settings
from backend.database.session import initialize_database
from backend.utils.logging import configure_logging, get_logger


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize and tear down process-wide backend services."""

    settings = get_settings()
    configure_logging(settings)
    initialize_database(settings)
    get_logger(__name__).info("mentat_backend_started", extra={"environment": settings.env})
    yield
    get_logger(__name__).info("mentat_backend_stopped")


def create_app() -> FastAPI:
    """Create the FastAPI application with all Mentat routers registered."""

    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router, prefix="/api")
    app.include_router(ai_router, prefix="/api")
    app.include_router(tools_router, prefix="/api")
    app.include_router(tasks_router, prefix="/api")
    app.include_router(memory_router, prefix="/api")
    return app
