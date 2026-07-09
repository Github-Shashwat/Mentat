from __future__ import annotations

from backend.core.events import OBSERVATION_CREATED, Event, EventBus, event_bus
from backend.tasks.task import Observation
from backend.tools.schemas import ToolExecutionRecord, ToolExecutionStatus


class Observer:
    def __init__(self, events: EventBus = event_bus) -> None:
        self._events = events

    async def observe(self, step_id: str, record: ToolExecutionRecord) -> Observation:
        errors = list(record.errors)
        warnings: list[str] = []
        missing: list[str] = []
        unexpected: list[str] = []
        if record.status in {ToolExecutionStatus.DENIED, ToolExecutionStatus.TIMEOUT}:
            warnings.append(f"Tool returned {record.status}.")
        if record.output in (None, "", [], {}):
            missing.append("Tool did not return useful output.")
        if record.status == ToolExecutionStatus.ERROR and not errors:
            unexpected.append("Tool failed without an explicit error message.")
        observation = Observation(
            step_id=step_id,
            summary=self._summarize(record),
            errors=errors,
            warnings=warnings,
            missing_information=missing,
            unexpected_outputs=unexpected,
            raw_output=record.output,
        )
        await self._events.publish(
            Event(name=OBSERVATION_CREATED, payload={"step_id": step_id, "status": record.status})
        )
        return observation

    def _summarize(self, record: ToolExecutionRecord) -> str:
        if record.status == ToolExecutionStatus.SUCCESS:
            return f"{record.tool} completed in {record.duration_ms:.0f} ms."
        return f"{record.tool} returned {record.status}: {'; '.join(record.errors)}"
