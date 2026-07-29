# Backend

## Responsibility

The backend hosts the FastAPI application and coordinates Mentat's AI core, tool runtime, task engine, memory system, and persistence.

## Important Files

- `main.py`: ASGI entry point
- `api/app.py`: FastAPI application factory
- `config.py`: environment-backed settings
- `core/container.py`: cached dependency construction

## Request Flow

Requests enter an API router, resolve a domain manager through `core/container.py`, execute backend logic, and return Pydantic response models.

## Extension Points

- Add routers under `backend/api`.
- Add domain managers in `backend/core/container.py`.
- Keep operating system access behind `backend/tools`.
