from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ToolHealth(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


class ToolExecutionStatus(StrEnum):
    SUCCESS = "success"
    ERROR = "error"
    DENIED = "denied"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class PermissionRequirement(BaseModel):
    name: str
    description: str
    risk_level: RiskLevel
    confirmation_required: bool = False
    dangerous: bool = False


class ToolMetadata(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]
    permissions: list[PermissionRequirement]
    examples: list[dict[str, Any]] = Field(default_factory=list)
    category: str
    version: str
    enabled: bool = True
    health: ToolHealth = ToolHealth.HEALTHY


class ToolExecutionRequest(BaseModel):
    tool: str
    input: dict[str, Any] = Field(default_factory=dict)
    approved: bool = False
    timeout_seconds: float | None = None
    working_directory: str | None = None


class ToolExecutionRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    tool: str
    status: ToolExecutionStatus
    started_at: datetime
    finished_at: datetime
    duration_ms: float
    input: dict[str, Any]
    output: Any | None = None
    errors: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolListResponse(BaseModel):
    tools: list[ToolMetadata]


class ToolHistoryResponse(BaseModel):
    history: list[ToolExecutionRecord]


def utc_now() -> datetime:
    return datetime.now(UTC)
