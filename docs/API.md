# API

## Purpose

The API is the contract between the frontend, local automation clients, and Mentat's backend managers.

## Health

```text
GET /api/health
```

## AI Core

```text
GET    /api/models
POST   /api/models/select
POST   /api/chat
WS     /api/chat/stream
GET    /api/sessions
POST   /api/sessions
DELETE /api/sessions/{session_id}
```

## Tools

```text
GET  /api/tools
GET  /api/tools/{tool}
POST /api/tools/execute
GET  /api/tools/history
```

## Tasks

```text
POST /api/tasks
GET  /api/tasks
GET  /api/tasks/{task_id}
GET  /api/tasks/{task_id}/graph
GET  /api/tasks/{task_id}/timeline
POST /api/tasks/{task_id}/cancel
WS   /api/tasks/{task_id}/stream
```

## Memory

```text
GET  /api/memory
POST /api/memory/search
POST /api/memory/index
GET  /api/knowledge
GET  /api/knowledge/graph
GET  /api/index/status
```

## Important Classes

- API schemas: `backend/core/interfaces.py`, `backend/tools/schemas.py`, `backend/tasks/task.py`, `backend/memory/models.py`
- Routers: `backend/api/ai.py`, `backend/api/tools.py`, `backend/api/tasks.py`, `backend/api/memory.py`

## Extension Points

- Add response models before exposing new routes.
- Keep endpoint behavior stable for the frontend.
- Document new public routes here and in OpenAPI descriptions.

## Future Improvements

- Add request and response examples.
- Add auth guidance if remote deployment becomes supported.
- Add API versioning before breaking changes.
