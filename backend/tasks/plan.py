from __future__ import annotations

from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.tasks.steps import Step


class PlanStatus(StrEnum):
    DRAFT = "draft"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIAL = "partial"


class Plan(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    goal: str
    workflow: str
    steps: list[Step] = Field(default_factory=list)
    status: PlanStatus = PlanStatus.DRAFT
    expected_outputs: list[str] = Field(default_factory=list)
