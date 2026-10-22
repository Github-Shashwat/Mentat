# Mentat

Mentat is a local-first autonomous AI workspace with streaming chat, persistent memory, secure tool execution, autonomous task planning, and extensible AI infrastructure. It is designed for developers who want an inspectable, self-hosted workspace that runs local models through Ollama while keeping project data, memory, and execution history on the user's machine.

Mentat is built with Python, FastAPI, React, TypeScript, Ollama, WebSockets, SQLite, ChromaDB, and Docker.

## Features

- Streaming AI chat over WebSockets
- Persistent chat sessions and local message history
- Ollama-backed model provider with multi-model configuration
- Context builder for system, developer, history, and user messages
- Persistent memory with working, episodic, semantic, and knowledge records
- ChromaDB vector retrieval with local embedding fallback
- Knowledge graph for indexed files, concepts, and relationships
- Secure tool execution framework with permission checks and structured history
- Autonomous task execution with planning, execution, observation, critique, and memory write-back
- React workspace for chat, tools, tasks, and memory exploration
- Docker and Docker Compose support for local deployment

## Screenshots

Screenshots will be added before the first public release.

- Chat workspace
- Tool runtime
- Task dashboard
- Memory explorer

## Architecture Overview

Mentat is organized as a local web application: a React frontend talks to a FastAPI backend, the backend coordinates model providers, and local stores hold sessions, tool history, memory, and indexed knowledge.

```mermaid
flowchart LR
  React["React + TypeScript"] --> FastAPI["FastAPI API"]
  FastAPI --> Core["AI Core"]
  Core --> LLM["LLM Manager"]
  LLM --> Context["Context Builder"]
  Context --> Provider["Ollama Provider"]
  Provider --> Ollama["Ollama"]
  FastAPI --> Tools["Tool Runtime"]
  FastAPI --> Tasks["Task Manager"]
  FastAPI --> Memory["Memory Manager"]
  Memory --> SQLite["SQLite / JSON Store"]
  Memory --> Chroma["ChromaDB"]
```

See [docs/ARCHITECTURE.md](docs/architecture.md) for deeper diagrams and request flows.

## Folder Structure

```text
backend/     FastAPI application, AI core, tool runtime, task engine, memory system
configs/     Runtime configuration, model definitions, memory settings, prompts
desktop/     Tauri desktop shell
docker/      Docker notes and container support
docs/        Public contributor documentation
frontend/    React + TypeScript workspace
scripts/     Local setup helpers
tests/       Backend test suite
```

## Installation

Prerequisites:

- Python 3.12
- Node.js 20 or newer
- npm
- Docker Desktop or Docker Engine, optional
- Ollama

Clone the repository:

```bash
git clone https://github.com/your-org/mentat.git
cd mentat
```

## Backend Setup

Windows:

```powershell
.\scripts\setup_windows.ps1
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload
```

Linux or macOS:

```bash
./scripts/setup_linux.sh
source .venv/bin/activate
uvicorn backend.main:app --reload
```

The API runs at `http://127.0.0.1:8000`.

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://127.0.0.1:5173`.

## Docker

```bash
docker compose up --build
```

Docker is intended for local evaluation and reproducible development. Production deployment should review volume paths, network exposure, and model hosting separately.

## Ollama Setup

Install Ollama, start the Ollama service, and pull at least one configured model:

```bash
ollama pull qwen3
ollama pull nomic-embed-text
```

Model definitions live in [configs/models.yaml](configs/models.yaml). Runtime provider settings live in [configs/runtime.yaml](configs/runtime.yaml).

## Configuration

Copy `.env.example` to `.env` and adjust local values as needed.

```dotenv
MENTAT_APP_NAME=Mentat
MENTAT_ENV=development
MENTAT_DATABASE_URL=sqlite:///./data/mentat.db
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Important configuration files:

- [configs/models.yaml](configs/models.yaml): available chat models
- [configs/runtime.yaml](configs/runtime.yaml): Ollama URL, selected model, session store
- [configs/memory.yaml](configs/memory.yaml): memory store and ChromaDB paths
- [configs/embeddings.yaml](configs/embeddings.yaml): embedding model behavior
- [configs/knowledge.yaml](configs/knowledge.yaml): indexing and graph settings
- [configs/prompts](configs/prompts): system, developer, chat, and summarizer prompts

## Running Locally

Start Ollama, then run the backend and frontend in separate terminals:

```bash
uvicorn backend.main:app --reload
```

```bash
cd frontend
npm run dev
```

Health check:

```bash
curl http://127.0.0.1:8000/api/health
```

API docs:

- Swagger UI: `http://127.0.0.1:8000/api/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/api/openapi.json`

## Development Workflow

Backend checks:

```bash
pytest
ruff check .
mypy backend
```

Frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

Recommended workflow:

1. Keep API behavior stable unless a change is explicitly scoped.
2. Add tests for backend behavior changes.
3. Keep frontend components focused on one view or interaction.
4. Update docs when request flows, configuration, or extension points change.

## Roadmap

- Harden permission prompts and long-running tool approval flows
- Add richer task streaming to the frontend
- Expand model provider support beyond Ollama
- Improve memory consolidation and graph maintenance
- Add screenshots, demo data, and release examples
- Package desktop builds for supported platforms

## Future Work

- Provider plugins for hosted LLM APIs
- Sandboxed tool runners with stronger isolation
- Import/export for memory and task history
- Better observability for generation latency and tool execution
- End-to-end tests for streaming and planner flows

## Contributing

Contributions are welcome once the public issue tracker is open. Please keep changes focused, preserve local-first behavior, and include documentation updates for new architecture or configuration concepts.

## License

License to be added before public release.
