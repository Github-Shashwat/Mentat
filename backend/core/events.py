from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.utils.logging import get_logger


class Event(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


EventHandler = Callable[[Event], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        self._logger = get_logger(__name__)

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        self._subscribers[event_name].append(handler)

    async def publish(self, event: Event) -> None:
        handlers = [*self._subscribers.get(event.name, []), *self._subscribers.get("*", [])]
        if not handlers:
            return
        results = await asyncio.gather(
            *(handler(event) for handler in handlers),
            return_exceptions=True,
        )
        for result in results:
            if isinstance(result, Exception):
                self._logger.error(
                    "event_handler_failed", extra={"event": event.name, "error": str(result)}
                )


MODEL_LOADED = "ModelLoaded"
GENERATION_STARTED = "GenerationStarted"
GENERATION_FINISHED = "GenerationFinished"
GENERATION_CANCELLED = "GenerationCancelled"
TOKEN_GENERATED = "TokenGenerated"
SESSION_CREATED = "SessionCreated"
SESSION_DELETED = "SessionDeleted"
CONVERSATION_UPDATED = "ConversationUpdated"
PLANNER_STARTED = "PlannerStarted"
PLANNER_FINISHED = "PlannerFinished"
TASK_CREATED = "TaskCreated"
TASK_COMPLETED = "TaskCompleted"
STEP_STARTED = "StepStarted"
STEP_FINISHED = "StepFinished"
OBSERVATION_CREATED = "ObservationCreated"
CRITIC_REVIEW = "CriticReview"
WORKFLOW_SELECTED = "WorkflowSelected"
MEMORY_CREATED = "MemoryCreated"
MEMORY_UPDATED = "MemoryUpdated"
MEMORY_RETRIEVED = "MemoryRetrieved"
KNOWLEDGE_INDEXED = "KnowledgeIndexed"
INDEX_COMPLETED = "IndexCompleted"
MEMORY_EXPIRED = "MemoryExpired"

event_bus = EventBus()
