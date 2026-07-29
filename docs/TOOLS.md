# Tools

## Purpose

The tool runtime is the only supported path for local computer interaction. It protects the rest of the system behind validation, permissions, timeouts, cancellation, and structured records.

## Architecture

`ToolManager` wraps `ToolRegistry`, `PermissionEngine`, and `ToolExecutor`. Built-in tools live in `backend/tools/builtins.py`.

## Request Flow

```mermaid
flowchart LR
  User["User / Planner"] --> API["/api/tools/execute"]
  API --> Manager["ToolManager"]
  Manager --> Permission["PermissionEngine"]
  Permission --> Executor["ToolExecutor"]
  Executor --> Tool["Tool"]
  Tool --> Record["ToolExecutionRecord"]
  Record --> History["Execution History"]
```

## Important Classes

- `Tool`: base class for tool implementations
- `ToolMetadata`: public metadata exposed to the UI
- `PermissionEngine`: risk and approval checks
- `ToolExecutor`: validation, timeout, cancellation, execution records
- `ToolContext`: working directory, allowed roots, cancellation state

## Extension Points

- Implement `Tool` for new local actions.
- Add metadata examples so the frontend can prefill input.
- Register tools in `builtin_tools`.
- Use permission requirements for high-risk operations.

## Future Improvements

- Add external approval queues.
- Add stronger filesystem sandbox policies.
- Add richer structured outputs per tool category.
