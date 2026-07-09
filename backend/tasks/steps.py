from __future__ import annotations

from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class Step(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    tool: str | None = None
    tool_input: dict[str, Any] = Field(default_factory=dict)
    dependencies: list[str] = Field(default_factory=list)
    expected_output: str = ""
    status: StepStatus = StepStatus.PENDING
    attempts: int = 0
    max_attempts: int = 2
    unnecessary_if: str | None = None
