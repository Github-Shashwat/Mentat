from __future__ import annotations

from backend.core.events import CRITIC_REVIEW, Event, EventBus, event_bus
from backend.tasks.steps import StepStatus
from backend.tasks.task import CriticReview, TaskRecord, TaskStatus


class Critic:
    def __init__(self, events: EventBus = event_bus) -> None:
        self._events = events

    async def review(self, task: TaskRecord) -> CriticReview:
        failed_steps = (
            [step for step in task.plan.steps if step.status == StepStatus.FAILED]
            if task.plan
            else []
        )
        pending_steps = (
            [step for step in task.plan.steps if step.status == StepStatus.PENDING]
            if task.plan
            else []
        )
        complete = bool(task.plan) and not failed_steps and not pending_steps
        retryable = [step for step in failed_steps if step.attempts < step.max_attempts]
        if complete:
            review = CriticReview(
                complete=True, quality="complete", feedback="Objective completed."
            )
            task.status = TaskStatus.COMPLETED
        elif retryable:
            review = CriticReview(
                complete=False,
                quality="needs_retry",
                additional_actions_required=True,
                feedback=f"{len(retryable)} failed step(s) can be retried.",
            )
        elif failed_steps:
            review = CriticReview(
                complete=False,
                quality="partial",
                feedback="Task partially completed with unrecovered failures.",
            )
            task.status = TaskStatus.PARTIAL
        else:
            review = CriticReview(
                complete=False,
                quality="in_progress",
                additional_actions_required=bool(pending_steps),
                feedback="Execution should continue.",
            )
        task.critic_reviews.append(review)
        await self._events.publish(
            Event(name=CRITIC_REVIEW, payload=review.model_dump(mode="json"))
        )
        return review
