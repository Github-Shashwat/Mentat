from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.core.container import get_task_manager
from backend.tasks.history import TaskHistory
from backend.tasks.manager import TaskManager
from backend.tools.schemas import (
    ToolExecutionRecord,
    ToolExecutionRequest,
    ToolExecutionStatus,
    utc_now,
)
from backend.workflows.executor import WorkflowEngine


class ApiFakeToolManager:
    async def execute(self, request: ToolExecutionRequest) -> ToolExecutionRecord:
        return ToolExecutionRecord(
            tool=request.tool,
            status=ToolExecutionStatus.SUCCESS,
            started_at=utc_now(),
            finished_at=utc_now(),
            duration_ms=1,
            input=request.input,
            output={"ok": True},
        )


def make_client(tmp_path: Path) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_task_manager] = lambda: TaskManager(
        workflow_engine=WorkflowEngine.create(get_tool_manager_for_tests()),
        history=TaskHistory(tmp_path / "tasks.json"),
    )
    return TestClient(app)


def get_tool_manager_for_tests() -> object:
    return ApiFakeToolManager()


def test_tasks_api_creates_task_and_returns_graph(tmp_path: Path) -> None:
    client = make_client(tmp_path)

    response = client.post("/api/tasks", json={"goal": "Show git status"})

    assert response.status_code == 201
    task = response.json()
    assert task["plan"]["workflow"] == "git_operations"
    graph = client.get(f"/api/tasks/{task['id']}/graph")
    assert graph.status_code == 200
    assert graph.json()["nodes"]


def test_tasks_api_returns_timeline_and_cancels_task(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    response = client.post("/api/tasks", json={"goal": "List files"})
    task_id = response.json()["id"]

    timeline = client.get(f"/api/tasks/{task_id}/timeline")
    cancelled = client.post(f"/api/tasks/{task_id}/cancel")

    assert timeline.status_code == 200
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
