# Architecture

Sentinel AI is organized as a modular local-first desktop workspace.

- `backend/api`: HTTP routes, request/response boundaries, and dependencies.
- `backend/database`: SQLite engine/session lifecycle and schema initialization.
- `backend/services`: application services and orchestration boundaries.
- `backend/agents`, `planner`, `memory`, `llm`, `tools`, `execution`, `permissions`: reserved modules for future AI workflow capability.
- `frontend`: user interface built with React and TypeScript.
- `desktop`: Tauri shell that hosts the frontend as a desktop application.

This foundation provides health checks, configuration, logging, database initialization, tests, and build tooling only.
