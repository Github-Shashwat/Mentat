from __future__ import annotations

from backend.core.events import STEP_FINISHED, STEP_STARTED, Event, EventBus, event_bus
from backend.tasks.steps import Step, StepStatus
from backend.tools.manager import ToolManager
from backend.tools.schemas import ToolExecutionRecord, ToolExecutionRequest, ToolExecutionStatus


class PlanExecutor:
    def __init__(self, tools: ToolManager, events: EventBus = event_bus) -> None:
        self._tools = tools
        self._events = events

    async def execute_step(
        self,
        step: Step,
        approved: bool,
        working_directory: str | None,
    ) -> ToolExecutionRecord:
        if step.tool is None:
            raise ValueError(f"Step {step.id} does not define a tool")
        step.status = StepStatus.RUNNING
        step.attempts += 1
        await self._events.publish(
            Event(name=STEP_STARTED, payload={"step_id": step.id, "tool": step.tool})
        )
        record = await self._tools.execute(
            ToolExecutionRequest(
                tool=step.tool,
                input=step.tool_input,
                approved=approved,
                timeout_seconds=30,
                working_directory=working_directory,
            )
        )
        step.status = (
            StepStatus.COMPLETED
            if record.status == ToolExecutionStatus.SUCCESS
            else StepStatus.FAILED
        )
        await self._events.publish(
            Event(name=STEP_FINISHED, payload={"step_id": step.id, "status": step.status})
        )
        return record
