from __future__ import annotations

from pathlib import Path

import pytest

from backend.agents.critic import Critic
from backend.agents.executor import PlanExecutor
from backend.agents.observer import Observer
from backend.agents.planner import Planner
from backend.agents.router import Router
from backend.tasks.history import TaskHistory
from backend.tasks.manager import TaskManager
from backend.tasks.task import TaskRecord, TaskRequest, TaskStatus
from backend.tools.schemas import (
    ToolExecutionRecord,
    ToolExecutionRequest,
    ToolExecutionStatus,
    utc_now,
)
from backend.workflows.executor import WorkflowEngine
from backend.workflows.registry import WorkflowRegistry


class FakeToolManager:
    def __init__(self, statuses: list[ToolExecutionStatus] | None = None) -> None:
        self.requests: list[ToolExecutionRequest] = []
        self._statuses = statuses or [ToolExecutionStatus.SUCCESS]

    async def execute(self, request: ToolExecutionRequest) -> ToolExecutionRecord:
        self.requests.append(request)
        index = min(len(self.requests) - 1, len(self._statuses) - 1)
        status = self._statuses[index]
        return ToolExecutionRecord(
            tool=request.tool,
            status=status,
            started_at=utc_now(),
            finished_at=utc_now(),
            duration_ms=1,
            input=request.input,
            output={"ok": status == ToolExecutionStatus.SUCCESS},
            errors=[] if status == ToolExecutionStatus.SUCCESS else ["simulated failure"],
        )


def engine_for(fake_tools: FakeToolManager) -> WorkflowEngine:
    workflows = WorkflowRegistry()
    return WorkflowEngine(
        planner=Planner(),
        router=Router(workflows),
        executor=PlanExecutor(fake_tools),  # type: ignore[arg-type]
        observer=Observer(),
        critic=Critic(),
    )


@pytest.mark.asyncio
async def test_planner_routes_git_goal_and_executes_tool() -> None:
    fake_tools = FakeToolManager()
    task = TaskRecord(goal="Show git status")

    result = await engine_for(fake_tools).run(task)

    assert result.status == TaskStatus.COMPLETED
    assert result.plan is not None
    assert result.plan.workflow == "git_operations"
    assert fake_tools.requests[0].tool == "git"


@pytest.mark.asyncio
async def test_failure_recovery_retries_failed_step() -> None:
    fake_tools = FakeToolManager([ToolExecutionStatus.ERROR, ToolExecutionStatus.SUCCESS])
    task = TaskRecord(goal="Show git status")

    result = await engine_for(fake_tools).run(task)

    assert result.status == TaskStatus.COMPLETED
    assert len(fake_tools.requests) == 2
    assert result.observations[0].errors == ["simulated failure"]


@pytest.mark.asyncio
async def test_execution_graph_and_timeline_are_generated() -> None:
    task = TaskRecord(goal="Analyze repository")

    result = await engine_for(FakeToolManager()).run(task)

    assert result.graph.nodes
    assert result.graph.edges
    assert any(event.phase == "planning" for event in result.timeline)
    assert any(event.phase == "critic" for event in result.timeline)


@pytest.mark.asyncio
async def test_task_manager_cancellation(tmp_path: Path) -> None:
    manager = TaskManager(
        workflow_engine=engine_for(FakeToolManager()),
        history=TaskHistory(tmp_path / "tasks.json"),
    )
    task = await manager.create_task(TaskRequest(goal="Show git status"))

    cancelled = await manager.cancel(task.id)

    assert cancelled.status == TaskStatus.CANCELLED
