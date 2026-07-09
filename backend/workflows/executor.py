from __future__ import annotations

from typing import Any, cast

from langgraph.graph import END, StateGraph

from backend.agents.critic import Critic
from backend.agents.executor import PlanExecutor
from backend.agents.observer import Observer
from backend.agents.planner import Planner
from backend.agents.router import Router
from backend.agents.state import ExecutionState
from backend.core.events import (
    PLANNER_FINISHED,
    PLANNER_STARTED,
    TASK_COMPLETED,
    Event,
    EventBus,
    event_bus,
)
from backend.memory.manager import MemoryManager
from backend.tasks.plan import PlanStatus
from backend.tasks.steps import StepStatus
from backend.tasks.task import (
    ExecutionGraphEdge,
    ExecutionGraphNode,
    TaskRecord,
    TaskStatus,
    TimelineEvent,
)
from backend.workflows.registry import WorkflowRegistry


class WorkflowEngine:
    def __init__(
        self,
        planner: Planner,
        router: Router,
        executor: PlanExecutor,
        observer: Observer,
        critic: Critic,
        memory: MemoryManager | None = None,
        events: EventBus = event_bus,
    ) -> None:
        self._planner = planner
        self._router = router
        self._executor = executor
        self._observer = observer
        self._critic = critic
        self._memory = memory
        self._events = events
        self._graph = self._build_graph()

    @classmethod
    def create(
        cls,
        tools: Any,
        workflows: WorkflowRegistry | None = None,
        memory: MemoryManager | None = None,
    ) -> WorkflowEngine:
        registry = workflows or WorkflowRegistry()
        return cls(
            planner=Planner(),
            router=Router(registry),
            executor=PlanExecutor(tools),
            observer=Observer(),
            critic=Critic(),
            memory=memory,
        )

    async def run(self, task: TaskRecord) -> TaskRecord:
        result = await self._graph.ainvoke({"task": task, "observations": [], "iteration": 0})
        return cast(TaskRecord, result["task"])

    def _build_graph(self) -> Any:
        graph = StateGraph(ExecutionState)
        graph.add_node("planner", self._planner_node)
        graph.add_node("execute", self._execute_node)
        graph.add_node("critic", self._critic_node)
        graph.set_entry_point("planner")
        graph.add_edge("planner", "execute")
        graph.add_edge("execute", "critic")
        graph.add_conditional_edges(
            "critic",
            self._should_continue,
            {"continue": "execute", "finish": END},
        )
        return graph.compile()

    async def _planner_node(self, state: ExecutionState) -> ExecutionState:
        task = state["task"]
        task.status = TaskStatus.PLANNING
        task.timeline.append(TimelineEvent(phase="planning", summary="Planner started."))
        await self._events.publish(Event(name=PLANNER_STARTED, payload={"task_id": task.id}))
        if self._memory is not None:
            memories = await self._memory.relevant_for_planning(task.goal)
            task.timeline.append(
                TimelineEvent(
                    phase="memory",
                    summary=f"Retrieved {len(memories)} relevant memories before planning.",
                    metadata={"memory_ids": [result.memory.id for result in memories]},
                )
            )
            task.metadata = task.metadata | {
                "memory_context": [
                    {
                        "title": result.memory.title,
                        "type": result.memory.type,
                        "score": result.score.total,
                    }
                    for result in memories
                ]
            }
        workflow = await self._router.route(task.goal)
        task.plan = self._planner.create_plan(task.goal, workflow)
        task.plan.status = PlanStatus.RUNNING
        task.status = TaskStatus.RUNNING
        task.timeline.append(
            TimelineEvent(
                phase="workflow",
                summary=f"Selected workflow: {workflow.name}.",
                metadata={"tools": workflow.preferred_tools},
            )
        )
        self._refresh_graph(task)
        await self._events.publish(Event(name=PLANNER_FINISHED, payload={"task_id": task.id}))
        return state

    async def _execute_node(self, state: ExecutionState) -> ExecutionState:
        task = state["task"]
        if task.plan is None or task.status == TaskStatus.CANCELLED:
            return state
        executable = self._next_executable_step(task)
        if executable is None:
            return state
        task.timeline.append(
            TimelineEvent(
                phase="execution",
                summary=f"Executing step: {executable.title}.",
                metadata={"step_id": executable.id, "tool": executable.tool},
            )
        )
        record = await self._executor.execute_step(
            executable,
            approved=task.approved,
            working_directory=task.working_directory,
        )
        observation = await self._observer.observe(executable.id, record)
        task.observations.append(observation)
        task.timeline.append(
            TimelineEvent(
                phase="observation",
                summary=observation.summary,
                metadata={"step_id": executable.id, "status": executable.status},
            )
        )
        self._refresh_graph(task)
        return state

    async def _critic_node(self, state: ExecutionState) -> ExecutionState:
        task = state["task"]
        review = await self._critic.review(task)
        task.timeline.append(
            TimelineEvent(
                phase="critic",
                summary=review.feedback,
                metadata={"quality": review.quality, "complete": review.complete},
            )
        )
        state["critic_review"] = review
        state["iteration"] = state.get("iteration", 0) + 1
        if review.complete:
            task.final_response = "Task completed successfully."
            task.timeline.append(TimelineEvent(phase="completion", summary=task.final_response))
            if self._memory is not None:
                await self._memory.store_completed_task(task)
            await self._events.publish(Event(name=TASK_COMPLETED, payload={"task_id": task.id}))
        elif task.status == TaskStatus.PARTIAL:
            task.final_response = (
                "Task partially completed. Review observations for unresolved issues."
            )
        return state

    def _should_continue(self, state: ExecutionState) -> str:
        task = state["task"]
        if state.get("iteration", 0) >= 12 or task.status in {
            TaskStatus.COMPLETED,
            TaskStatus.PARTIAL,
        }:
            return "finish"
        if task.plan is None:
            return "finish"
        if self._next_executable_step(task) is None:
            return "finish"
        return "continue"

    def _next_executable_step(self, task: TaskRecord) -> Any | None:
        if task.plan is None:
            return None
        failed_final = {
            step.id
            for step in task.plan.steps
            if step.status == StepStatus.FAILED and step.attempts >= step.max_attempts
        }
        completed = {step.id for step in task.plan.steps if step.status == StepStatus.COMPLETED}
        for step in task.plan.steps:
            if step.status == StepStatus.FAILED and step.attempts < step.max_attempts:
                return step
            if step.status != StepStatus.PENDING:
                continue
            if any(dependency in failed_final for dependency in step.dependencies):
                step.status = StepStatus.SKIPPED
                task.timeline.append(
                    TimelineEvent(
                        phase="execution",
                        summary=f"Skipped step because a dependency failed: {step.title}.",
                        metadata={"step_id": step.id},
                    )
                )
                continue
            if all(dependency in completed for dependency in step.dependencies):
                return step
        return None

    def _refresh_graph(self, task: TaskRecord) -> None:
        nodes = [
            ExecutionGraphNode(id="planner", label="Planner", kind="planner", status="completed"),
            ExecutionGraphNode(id="critic", label="Critic", kind="critic", status=task.status),
        ]
        edges = [ExecutionGraphEdge(source="planner", target="critic", label="reviews")]
        if task.plan is not None:
            previous = "planner"
            for step in task.plan.steps:
                nodes.append(
                    ExecutionGraphNode(
                        id=step.id,
                        label=step.title,
                        kind=f"tool:{step.tool}",
                        status=step.status,
                    )
                )
                edges.append(ExecutionGraphEdge(source=previous, target=step.id, label="next"))
                previous = step.id
            edges.append(ExecutionGraphEdge(source=previous, target="critic", label="observe"))
        task.graph.nodes = nodes
        task.graph.edges = edges
