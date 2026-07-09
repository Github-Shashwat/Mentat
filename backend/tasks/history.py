from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from backend.core.config import PROJECT_ROOT
from backend.tasks.task import TaskRecord


class TaskStoreData(BaseModel):
    tasks: list[TaskRecord] = Field(default_factory=list)


class TaskHistory:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path or PROJECT_ROOT / "data" / "tasks.json"
        self._data = self._load()

    def _load(self) -> TaskStoreData:
        if not self._path.exists():
            return TaskStoreData()
        return TaskStoreData.model_validate_json(self._path.read_text(encoding="utf-8"))

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(self._data.model_dump_json(indent=2), encoding="utf-8")

    def add(self, task: TaskRecord) -> None:
        self._data.tasks.insert(0, task)
        self._save()

    def update(self, task: TaskRecord) -> None:
        self._data.tasks = [
            task if existing.id == task.id else existing for existing in self._data.tasks
        ]
        self._save()

    def list(self) -> list[TaskRecord]:
        return self._data.tasks

    def get(self, task_id: str) -> TaskRecord:
        for task in self._data.tasks:
            if task.id == task_id:
                return task
        raise KeyError(f"Unknown task: {task_id}")
