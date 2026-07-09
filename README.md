# Sentinel AI

Sentinel AI is a production-grade desktop AI operating system foundation. It is local-first, modular, and prepared for autonomous workspace capabilities, but this initial foundation intentionally does not implement AI behavior yet.

## Stack

- Python 3.12 backend with FastAPI
- SQLite database
- React + TypeScript frontend with Vite
- Tauri desktop shell
- Docker and Docker Compose
- Pytest, Ruff, MyPy, Vitest, ESLint, and GitHub Actions CI

## Quick Start

```powershell
cd sentinel-ai
.\scripts\setup_windows.ps1
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload
```

In another terminal:

```powershell
cd sentinel-ai\frontend
npm run dev
```

Linux/macOS:

```bash
cd sentinel-ai
./scripts/setup_linux.sh
source .venv/bin/activate
uvicorn backend.main:app --reload
```

## Health Check

```bash
curl http://127.0.0.1:8000/api/health
```

## AI Core

The AI Core lives in `backend/core` and `backend/llm`. It is event-driven and designed as the foundation for future planner, memory, permission, and tool-execution systems.

Key modules:

- `backend/core/events.py`: asynchronous event bus with model, generation, token, session, and conversation events.
- `backend/core/registry.py`: model registry and metadata-only tool registry.
- `backend/core/prompts.py`: dynamic prompt loader for files in `configs/prompts`.
- `backend/core/session.py`: persisted sessions, active conversation restoration, titles, and message history.
- `backend/core/context.py`: context assembly from system prompt, developer prompt, history, and the current user message.
- `backend/core/streaming.py`: stream lifecycle, cancellation tokens, token events, latency, and token-rate logging.
- `backend/llm/providers.py`: Ollama provider implementation.
- `backend/llm/manager.py`: provider-independent model selection, chat, and streaming orchestration.

The AI Core does not execute tools. `ToolRegistry` only stores tool metadata: name, description, parameters, permissions, version, and enabled state. Future planner agents can inspect this registry without coupling themselves to implementation details.

## Model System

Models are loaded from `configs/models.yaml`. Add or change local models by editing YAML rather than Python code. The default runtime model and Ollama server URL live in `configs/runtime.yaml`.

Included model entries:

- Qwen3
- Gemma3
- Phi-4 Mini
- Llama 3.2

Only Ollama is implemented today, but the `LLMProvider` interface allows OpenAI, Anthropic, or other providers to be added without changing application logic.

## Prompt System

Prompts are loaded dynamically from `configs/prompts`:

- `system.md`
- `developer.md`
- `chat.md`
- `summarizer.md`

No production prompts are hardcoded into Python modules.

## Session Management

Sessions are persisted to the path configured by `session_store_path` in `configs/runtime.yaml`. Each session includes a conversation ID, title, active model reference, timestamps, and message history. The active session is restored on startup.

## Streaming Pipeline

The frontend uses `WebSocket /api/chat/stream`. The backend accepts a chat request, builds context, calls the selected provider, emits token chunks as they arrive, and publishes events:

- `GenerationStarted`
- `TokenGenerated`
- `GenerationFinished`
- `GenerationCancelled`
- `ConversationUpdated`

The WebSocket accepts a `{ "type": "cancel" }` message to cancel active generation.

## AI API

```text
GET    /api/models
POST   /api/models/select
POST   /api/chat
WS     /api/chat/stream
GET    /api/sessions
POST   /api/sessions
DELETE /api/sessions/{id}
```

## Tool Runtime

The Tool Runtime lives in `backend/tools` and is the only supported path for computer interaction. LLMs and future planner agents must call tools through the common registry and executor instead of touching the operating system directly.

Core modules:

- `base.py`: abstract `Tool` class used by every tool.
- `schemas.py`: metadata, permission, request, health, and history schemas.
- `permissions.py`: permission engine with allowed-path enforcement, risk levels, and approval checks.
- `registry.py`: runtime registry for tool implementations and metadata.
- `executor.py`: validation, permission checks, timeout handling, cancellation handling, logging, execution, and structured result records.
- `manager.py`: application facade used by the API.
- `tool_context.py`: execution context with working directory, allowed roots, and cancellation state.

Built-in tools:

- `filesystem`: read, write, search, list, copy, move, rename, and approved delete inside allowed roots.
- `git`: clone, status, commit, diff, branch, log, checkout, pull, and approved push.
- `terminal`: approved shell command execution with stdout, stderr, exit code, timeout, and working directory capture.
- `python`: approved Python script execution with output and exception capture.
- `browser`: Playwright-backed headless browser actions.
- `document`: text and metadata extraction for supported document formats.
- `notification`: desktop notification request bridge.

Every tool returns structured execution records with status, duration, input, output, errors, and metadata. High-risk actions such as terminal execution, Python execution, file deletion, and git push require approval.

Tool API:

```text
GET  /api/tools
POST /api/tools/execute
GET  /api/tools/history
GET  /api/tools/{tool}
```

## Autonomous Planning Layer

The planning layer lives in `backend/agents`, `backend/tasks`, and `backend/workflows`. It is built on top of the AI Core event bus and the Tool Runtime. The planner never directly accesses the operating system; every action is represented as a plan step and executed through `ToolManager`.

Core modules:

- `backend/tasks`: task, plan, step, observation, graph, timeline, and persistent history models.
- `backend/workflows/registry.py`: reusable workflow templates for repository analysis, document summarization, research, file organization, Python execution, and git operations.
- `backend/workflows/executor.py`: LangGraph state graph connecting planner, tool execution, observation, critic review, and loop termination.
- `backend/agents/planner.py`: creates structured plans from routed workflows.
- `backend/agents/router.py`: selects workflow/tool families from task intent.
- `backend/agents/executor.py`: executes one tool step at a time through the Tool Runtime.
- `backend/agents/observer.py`: summarizes tool results and detects errors, warnings, missing information, and unexpected output.
- `backend/agents/critic.py`: evaluates completeness, quality, retries, partial completion, and termination.

Planner events:

- `PlannerStarted`
- `PlannerFinished`
- `TaskCreated`
- `TaskCompleted`
- `StepStarted`
- `StepFinished`
- `ObservationCreated`
- `CriticReview`
- `WorkflowSelected`

Task API:

```text
POST /api/tasks
GET  /api/tasks
GET  /api/tasks/{id}
GET  /api/tasks/{id}/graph
GET  /api/tasks/{id}/timeline
POST /api/tasks/{id}/cancel
WS   /api/tasks/{id}/stream
```

The frontend includes a Task Dashboard with planner status, current step/tool/observation, progress, execution graph, execution tree, task history, timeline, and cancellation.

## Sentinel Memory

Sentinel Memory lives in `backend/memory`. It is a persistent cognitive system, separate from chat history, and the planner integrates with it only through `MemoryManager`.

Memory types:

- Working memory: current task, observations, recent tool outputs, planner state, and temporary context.
- Episodic memory: completed tasks, conversations, execution graphs, workflow history, project history.
- Semantic memory: user preferences, known projects, technology stack, folders, coding style, and workflow patterns.
- Knowledge base: indexed PDFs, Markdown, TXT, DOCX, source code, CSV, JSON, and web/document content.

Core modules:

- `manager.py`: facade for planner/API access to memory, retrieval, indexing, graph, and consolidation.
- `embeddings.py`: Ollama `nomic-embed-text` embeddings with deterministic local fallback.
- `memory_store.py`: persistent JSON store plus ChromaDB vector collection integration.
- `retriever.py`: ranking by importance, recency, frequency, and embedding similarity.
- `indexer.py`: recursive and incremental document/code indexing.
- `knowledge_base.py`: lightweight graph with projects, files, concepts, technologies, and task-oriented relationships.
- `summarizer.py`: compresses task/conversation history into durable memories.

Memory API:

```text
GET  /api/memory
POST /api/memory/search
POST /api/memory/index
GET  /api/knowledge
GET  /api/knowledge/graph
GET  /api/index/status
```

Configuration:

- `configs/memory.yaml`
- `configs/embeddings.yaml`
- `configs/knowledge.yaml`

The planner retrieves relevant memories before planning and stores useful task summaries after completion. It never talks to ChromaDB, files, embeddings, or the knowledge graph directly.

## Project Layout

```text
backend/    FastAPI application and modular backend domains
frontend/   React + TypeScript interface
desktop/    Tauri shell
configs/    Runtime configuration files
docker/     Docker support files
docs/       Architecture and operational notes
scripts/    Local setup helpers
tests/      Backend tests
```

## Docker

```bash
docker compose up --build
```

## Development Checks

```bash
pytest
ruff check .
mypy backend
cd frontend && npm run build
```
