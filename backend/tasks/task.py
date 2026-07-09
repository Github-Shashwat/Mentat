from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.tasks.plan import Plan
from backend.tasks.steps import StepStatus
from backend.tools.schemas import utc_now


class TaskStatus(StrEnum):
    CREATED = "created"
    PLANNING = "planning"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIAL = "partial"


class TaskRequest(BaseModel):
    goal: str
    approved: bool = False
    working_directory: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Observation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    step_id: str
    summary: str
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    unexpected_outputs: list[str] = Field(default_factory=list)
    raw_output: Any | None = None
    created_at: datetime = Field(default_factory=utc_now)


class ExecutionGraphNode(BaseModel):
    id: str
    label: str
    kind: str
    status: str


class ExecutionGraphEdge(BaseModel):
    source: str
    target: str
    label: str = ""


class ExecutionGraph(BaseModel):
    nodes: list[ExecutionGraphNode] = Field(default_factory=list)
    edges: list[ExecutionGraphEdge] = Field(default_factory=list)


class TimelineEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    phase: str
    summary: str
    timestamp: datetime = Field(default_factory=utc_now)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CriticReview(BaseModel):
    complete: bool
    quality: str
    additional_actions_required: bool = False
    feedback: str = ""


class TaskRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    goal: str
    status: TaskStatus = TaskStatus.CREATED
    approved: bool = False
    working_directory: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    plan: Plan | None = None
    observations: list[Observation] = Field(default_factory=list)
    critic_reviews: list[CriticReview] = Field(default_factory=list)
    graph: ExecutionGraph = Field(default_factory=ExecutionGraph)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    final_response: str = ""
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    def progress(self) -> float:
        if self.plan is None or not self.plan.steps:
            return 0.0
        completed = sum(1 for step in self.plan.steps if step.status == StepStatus.COMPLETED)
        return completed / len(self.plan.steps)
