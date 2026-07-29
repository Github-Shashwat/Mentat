from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.dependencies import settings_dependency
from backend.config import Settings

health_router = APIRouter(tags=["health"])
SettingsDep = Annotated[Settings, Depends(settings_dependency)]


class HealthResponse(BaseModel):
    """Health payload returned by `/api/health`."""

    status: str
    service: str
    environment: str
    timestamp: datetime


@health_router.get("/health", response_model=HealthResponse)
async def health(settings: SettingsDep) -> HealthResponse:
    """Return service identity and liveness metadata."""

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.env,
        timestamp=datetime.now(UTC),
    )
