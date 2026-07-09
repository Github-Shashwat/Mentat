from __future__ import annotations

from backend.core.events import WORKFLOW_SELECTED, Event, EventBus, event_bus
from backend.workflows.registry import WorkflowRegistry, WorkflowTemplate


class Router:
    def __init__(self, workflows: WorkflowRegistry, events: EventBus = event_bus) -> None:
        self._workflows = workflows
        self._events = events

    async def route(self, goal: str) -> WorkflowTemplate:
        workflow = self._workflows.match(goal)
        await self._events.publish(
            Event(name=WORKFLOW_SELECTED, payload={"workflow": workflow.name, "goal": goal})
        )
        return workflow
