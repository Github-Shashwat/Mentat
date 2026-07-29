# API

## Responsibility

API routers expose Mentat functionality over HTTP and WebSockets.

## Important Files

- `app.py`: app factory and router registration
- `ai.py`: models, sessions, chat, streaming
- `tools.py`: tool metadata, execution, history
- `tasks.py`: task lifecycle and graph/timeline views
- `memory.py`: memory search, indexing, knowledge graph
- `routes.py`: health endpoint

## Request Flow

Routers validate input, call a manager dependency, translate domain exceptions into HTTP errors, and return response models.

## Extension Points

Create narrow routers with explicit Pydantic models and register them in `create_app`.
