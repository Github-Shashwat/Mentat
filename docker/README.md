# Docker

## Responsibility

Docker support provides a reproducible local backend container for evaluation and development.

## Important Files

- `../Dockerfile`: builds the FastAPI backend image
- `../docker-compose.yml`: starts the backend and persists local data in a named volume

## Request Flow

Docker runs the same `backend.main:app` ASGI application as local development. The container reads `.env.example` defaults and exposes the API on port `8000`.

## Extension Points

Add supporting container assets here if Mentat needs separate services for local development. Keep production deployment guidance explicit because Mentat is local-first by default.
