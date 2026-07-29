# Architecture

## Purpose

Mentat is a local-first autonomous AI workspace. The architecture keeps model access, tool execution, memory, and task planning behind explicit backend managers so the React frontend remains a thin workspace UI.

## Overall Architecture

```mermaid
flowchart TD
  User["User"] --> Frontend["React + TypeScript Frontend"]
  Frontend --> FastAPI["FastAPI Routers"]
  FastAPI --> LLMManager["LLMManager"]
  LLMManager --> ContextBuilder["ContextBuilder"]
  ContextBuilder --> Provider["OllamaProvider"]
  Provider --> Ollama["Ollama"]
  FastAPI --> ToolManager["ToolManager"]
  FastAPI --> TaskManager["TaskManager"]
  TaskManager --> WorkflowEngine["WorkflowEngine"]
  WorkflowEngine --> ToolManager
  WorkflowEngine --> MemoryManager["MemoryManager"]
  FastAPI --> MemoryManager
  MemoryManager --> Store["MemoryStore"]
  Store --> Chroma["ChromaDB"]
  Store --> Disk["Local JSON / SQLite Data"]
```

## Chat Request Flow

```mermaid
sequenceDiagram
  participant UI as Frontend
  participant API as FastAPI
  participant LLM as LLMManager
  participant Context as ContextBuilder
  participant Provider as OllamaProvider
  participant Ollama

  UI->>API: POST /api/chat
  API->>LLM: chat(GenerationRequest)
  LLM->>Context: build(session, message)
  LLM->>Provider: generate(model, messages, options)
  Provider->>Ollama: /api/chat or /api/generate
  Ollama-->>Provider: tokens
  Provider-->>LLM: response text
  LLM-->>API: GenerationResult
  API-->>UI: JSON response
```

## Streaming Pipeline

```mermaid
sequenceDiagram
  participant User
  participant WS as WebSocket
  participant Router as chat_stream router
  participant LLM as LLMManager
  participant Stream as StreamingManager
  participant Provider as OllamaProvider
  participant Ollama
  participant React

  User->>React: Send message
  React->>WS: /api/chat/stream
  WS->>Router: GenerationRequest
  Router->>LLM: stream_chat()
  LLM->>Stream: create_token()
  LLM->>Provider: stream_generate()
  Provider->>Ollama: streaming request
  Ollama-->>Provider: token lines
  Provider-->>Stream: tokens
  Stream-->>LLM: StreamChunk
  LLM-->>Router: StreamChunk
  Router-->>React: JSON chunk
```

## Tool Execution

```mermaid
flowchart LR
  User["User"] --> API["Tool API"]
  API --> Permission["Permission Engine"]
  Permission --> Runtime["Tool Runtime"]
  Runtime --> Tool["Built-in Tool"]
  Tool --> Result["Structured Result"]
  Result --> History["Execution History"]
```

## Task Execution

```mermaid
flowchart LR
  Goal["Goal"] --> Planner["Planner"]
  Planner --> Execution["Execution"]
  Execution --> Observation["Observation"]
  Observation --> Memory["Memory"]
  Memory --> Critic["Critic"]
  Critic --> Completion["Completion"]
```

## Memory System

```mermaid
flowchart LR
  User["User / Task"] --> Store["Memory Store"]
  Store --> Vector["Vector Search"]
  Store --> Graph["Knowledge Graph"]
  Vector --> Context["Context Builder"]
  Graph --> Context
  Context --> LLM["LLM"]
```

## Important Classes

- `backend.api.app.create_app`: FastAPI application factory
- `backend.llm.manager.LLMManager`: model selection, chat, streaming orchestration
- `backend.core.context.ContextBuilder`: prompt and message assembly
- `backend.core.streaming.StreamingManager`: stream lifecycle and cancellation
- `backend.tools.manager.ToolManager`: tool registry, executor, history facade
- `backend.tasks.manager.TaskManager`: task creation and cancellation
- `backend.workflows.executor.WorkflowEngine`: planner/executor/observer/critic loop
- `backend.memory.manager.MemoryManager`: memory facade and indexing entry point

## Extension Points

- Add model providers by implementing `LLMProvider` and registering it in `backend/core/container.py`.
- Add tools by implementing the `Tool` interface and registering through `backend/tools/builtins.py`.
- Add workflows through `backend/workflows/registry.py`.
- Add memory ranking behavior in `backend/memory/retriever.py`.

## Future Improvements

- Stream task events to the UI with the same clarity as chat tokens.
- Add provider-specific health checks and capability metadata.
- Persist knowledge graph state separately from process memory.
- Add architecture decision records for major subsystem changes.
