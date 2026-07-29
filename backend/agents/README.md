# Agents

## Responsibility

Agents implement the planner, router, executor, observer, critic, and prompt logic used by autonomous workflows.

## Important Files

- `planner.py`: structured plan creation
- `router.py`: workflow/tool family selection
- `executor.py`: tool-step execution
- `observer.py`: result summarization
- `critic.py`: completion and retry review

## Request Flow

`WorkflowEngine` calls agents in sequence: route, plan, execute, observe, critique, and finalize.

## Extension Points

Add agent behavior behind existing workflow boundaries so tool and memory access remain mediated.
