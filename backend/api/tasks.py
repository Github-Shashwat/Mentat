from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, WebSocket, status

from backend.core.container import get_task_manager
from backend.tasks.manager import TaskManager
from backend.tasks.task import ExecutionGraph, TaskRecord, TaskRequest, TimelineEvent

tasks_router = APIRouter(tags=["tasks"])
TaskManagerDep = Annotated[TaskManager, Depends(get_task_manager)]


@tasks_router.post("/tasks", response_model=TaskRecord, status_code=status.HTTP_201_CREATED)
async def create_task(payload: TaskRequest, manager: TaskManagerDep) -> TaskRecord:
    return await manager.create_task(payload)


@tasks_router.get("/tasks", response_model=list[TaskRecord])
async def list_tasks(manager: TaskManagerDep) -> list[TaskRecord]:
    return manager.list_tasks()


@tasks_router.get("/tasks/{task_id}", response_model=TaskRecord)
async def get_task(task_id: str, manager: TaskManagerDep) -> TaskRecord:
    try:
        return manager.get_task(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@tasks_router.get("/tasks/{task_id}/graph", response_model=ExecutionGraph)
async def get_task_graph(task_id: str, manager: TaskManagerDep) -> ExecutionGraph:
    return get_task_record(task_id, manager).graph


@tasks_router.get("/tasks/{task_id}/timeline", response_model=list[TimelineEvent])
async def get_task_timeline(task_id: str, manager: TaskManagerDep) -> list[TimelineEvent]:
    return get_task_record(task_id, manager).timeline


@tasks_router.post("/tasks/{task_id}/cancel", response_model=TaskRecord)
async def cancel_task(task_id: str, manager: TaskManagerDep) -> TaskRecord:
    try:
        return await manager.cancel(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@tasks_router.websocket("/tasks/{task_id}/stream")
async def stream_task(task_id: str, websocket: WebSocket, manager: TaskManagerDep) -> None:
    await websocket.accept()
    task = get_task_record(task_id, manager)
    for event in task.timeline:
        await websocket.send_json(event.model_dump(mode="json"))
    await websocket.close()


def get_task_record(task_id: str, manager: TaskManager) -> TaskRecord:
    try:
        return manager.get_task(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
