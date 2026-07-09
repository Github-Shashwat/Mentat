from __future__ import annotations

from typing import TypedDict

from backend.tasks.task import CriticReview, Observation, TaskRecord


class ExecutionState(TypedDict, total=False):
    task: TaskRecord
    observations: list[Observation]
    critic_review: CriticReview
    iteration: int
    cancelled: bool
