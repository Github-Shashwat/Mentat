# Tools

## Responsibility

Tools provide controlled local actions for users and autonomous task execution.

## Important Files

- `base.py`: tool interface
- `schemas.py`: tool metadata and execution records
- `permissions.py`: permission engine
- `executor.py`: validation, timeouts, cancellation, history
- `builtins.py`: built-in tool implementations

## Request Flow

Requests go through `ToolManager`, permission checks, `ToolExecutor`, and a concrete tool before returning a `ToolExecutionRecord`.

## Extension Points

Add a `Tool` implementation, define clear metadata and examples, and register it in `builtin_tools`.
