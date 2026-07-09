from backend.tasks.task import TaskRecord


class MemorySummarizer:
    def summarize_task(self, task: TaskRecord) -> str:
        observations = "\n".join(observation.summary for observation in task.observations[:20])
        workflow = task.plan.workflow if task.plan is not None else "unknown"
        return (
            f"Goal: {task.goal}\n"
            f"Status: {task.status}\n"
            f"Workflow: {workflow}\n"
            f"Final response: {task.final_response}\n"
            f"Observations:\n{observations}"
        )

    def summarize_conversation(self, messages: list[str]) -> str:
        joined = "\n".join(messages)
        return joined[:4000]
