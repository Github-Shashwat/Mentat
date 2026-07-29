# Backend

## Purpose

The backend exposes Mentat's API, owns application state, and mediates access to local models, tools, tasks, and memory.

## Architecture

The FastAPI app is created in `backend/api/app.py`. Routers live in `backend/api`, while domain behavior lives in `backend/core`, `backend/llm`, `backend/tools`, `backend/tasks`, `backend/workflows`, and `backend/memory`.

## Request Flow

1. A router validates the request with Pydantic models.
2. Dependencies resolve cached managers from `backend/core/container.py`.
3. The manager coordinates domain objects and persistence.
4. The router returns a Pydantic response model or raises an HTTP error.

## Important Classes

- `Settings`: environment-backed runtime settings
- `LLMManager`: provider-independent chat entry point
- `ToolManager`: execution facade for tools
- `TaskManager`: autonomous task lifecycle facade
- `MemoryManager`: memory and indexing facade

## Extension Points

- Add routers in `backend/api` and include them in `create_app`.
- Add cached managers in `backend/core/container.py`.
- Keep external API schemas in explicit Pydantic models.

## Future Improvements

- Add integration tests around lifespan startup.
- Add OpenAPI examples for common chat, tool, task, and memory requests.
- Add structured metrics for latency and tool execution outcomes.
