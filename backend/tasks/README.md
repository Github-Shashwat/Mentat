# Tasks

## Responsibility

Tasks model autonomous work: goals, plans, steps, observations, execution graphs, timelines, and final responses.

## Important Files

- `manager.py`: task lifecycle facade
- `task.py`: task request and record models
- `plan.py`: plan models
- `steps.py`: step models
- `history.py`: task history store

## Request Flow

`TaskManager` creates a `TaskRecord`, runs it through `WorkflowEngine`, stores updated history, and returns the task state to the API.

## Extension Points

Add task state fields carefully because the frontend and API depend on these models.
