# Tasks

## Purpose

Tasks let Mentat turn a goal into a planned sequence of tool-mediated actions, observations, review, and completion.

## Architecture

The task layer lives in `backend/tasks`, `backend/agents`, and `backend/workflows`. `TaskManager` owns lifecycle operations. `WorkflowEngine` connects planner, executor, observer, critic, tool runtime, and memory.

## Request Flow

```mermaid
flowchart LR
  Goal["Goal"] --> TaskManager["TaskManager"]
  TaskManager --> Planner["Planner"]
  Planner --> Plan["Plan Steps"]
  Plan --> Executor["Agent Executor"]
  Executor --> Tools["ToolManager"]
  Tools --> Observation["Observer"]
  Observation --> Critic["Critic"]
  Critic --> Memory["MemoryManager"]
  Memory --> Result["TaskRecord"]
```

## Important Classes

- `TaskManager`: create, run, list, cancel
- `TaskRecord`: task state, plan, observations, graph, timeline
- `WorkflowEngine`: orchestrates the autonomous loop
- `PlannerAgent`: creates structured plans
- `ExecutorAgent`: executes tool steps
- `ObserverAgent`: summarizes outputs
- `CriticAgent`: decides completion and retry behavior

## Extension Points

- Add workflow templates in `backend/workflows/registry.py`.
- Add planner routing behavior in `backend/agents/router.py`.
- Add task timeline events in workflow execution.

## Future Improvements

- Make task execution fully asynchronous after creation.
- Stream task events to the UI.
- Add richer retry policies and user approval pauses.
