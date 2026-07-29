# Tests

## Responsibility

Tests verify backend behavior for health checks, AI core flows, Ollama provider behavior, memory, tools, tasks, and planner execution.

## Important Files

- `test_ai_core.py`: prompts, sessions, models, streaming manager behavior
- `test_tool_runtime.py`: built-in tool execution and permissions
- `test_tasks_api.py`: task API behavior
- `test_memory_runtime.py`: retrieval, indexing, graph, task memory
- `test_ollama_provider.py`: Ollama API compatibility

## Request Flow

Tests use pytest and local/mocked dependencies to exercise backend managers and API routes without requiring a live Ollama server for provider unit coverage.

## Extension Points

Add focused tests beside the subsystem being changed and prefer mocks for external services unless the test is explicitly integration-level.
