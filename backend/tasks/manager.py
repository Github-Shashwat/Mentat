from __future__ import annotations

import asyncio

from backend.core.events import TASK_CREATED, Event, EventBus, event_bus
from backend.tasks.history import TaskHistory
from backend.tasks.task import TaskRecord, TaskRequest, TaskStatus, TimelineEvent
from backend.workflows.executor import WorkflowEngine


class TaskManager:
    """Creates, runs, lists, and cancels autonomous task records."""

    def __init__(
        self,
        workflow_engine: WorkflowEngine,
        history: TaskHistory | None = None,
        events: EventBus = event_bus,
    ) -> None:
        self._engine = workflow_engine
        self._history = history or TaskHistory()
        self._events = events
        self._running: dict[str, asyncio.Task[TaskRecord]] = {}
        self._cancelled: set[str] = set()

    def list_tasks(self) -> list[TaskRecord]:
        """Return known tasks from persistent task history."""

        return self._history.list()

    def get_task(self, task_id: str) -> TaskRecord:
        """Return a task by id or raise when it is unknown."""

        return self._history.get(task_id)

    async def create_task(self, request: TaskRequest) -> TaskRecord:
        """Create a task record and run it through the workflow engine."""

        task = TaskRecord(
            goal=request.goal,
            approved=request.approved,
            working_directory=request.working_directory,
        )
        task.timeline.append(TimelineEvent(phase="created", summary="Task created."))
        self._history.add(task)
        await self._events.publish(Event(name=TASK_CREATED, payload={"task_id": task.id}))
        result = await self.run_task(task.id)
        return result

    async def run_task(self, task_id: str) -> TaskRecord:
        """Execute an existing task unless it has already been cancelled."""

        task = self.get_task(task_id)
        if task.id in self._cancelled:
            task.status = TaskStatus.CANCELLED
            task.timeline.append(
                TimelineEvent(phase="cancelled", summary="Task cancelled before start.")
            )
            self._history.update(task)
            return task
        result = await self._engine.run(task)
        self._history.update(result)
        return result

    async def cancel(self, task_id: str) -> TaskRecord:
        """Mark a task cancelled and cancel the running asyncio task if present."""

        self._cancelled.add(task_id)
        running = self._running.get(task_id)
        if running is not None:
            running.cancel()
        task = self.get_task(task_id)
        task.status = TaskStatus.CANCELLED
        task.timeline.append(
            TimelineEvent(phase="cancelled", summary="Task cancellation requested.")
        )
        self._history.update(task)
        return task
