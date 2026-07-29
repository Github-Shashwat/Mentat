# Streaming

## Purpose

Mentat streams model output so users see local model responses as tokens arrive.

## Architecture

The frontend opens `WS /api/chat/stream`. The router accepts one generation request, starts a cancellation listener, and forwards chunks from `LLMManager.stream_chat`.

## Request Flow

```mermaid
sequenceDiagram
  participant User
  participant React
  participant Router
  participant LLMManager
  participant StreamingManager
  participant OllamaProvider
  participant Ollama

  User->>React: Submit prompt
  React->>Router: WebSocket connect
  React->>Router: GenerationRequest
  Router->>LLMManager: stream_chat
  LLMManager->>StreamingManager: create_token
  LLMManager->>OllamaProvider: stream_generate
  OllamaProvider->>Ollama: POST streaming request
  Ollama-->>OllamaProvider: token line
  OllamaProvider-->>StreamingManager: token
  StreamingManager-->>LLMManager: StreamChunk
  LLMManager-->>Router: StreamChunk
  Router-->>React: JSON chunk
```

## Important Classes

- `chat_stream`: WebSocket router function
- `LLMManager.stream_chat`: session, model, context, provider, persistence
- `StreamingManager`: lifecycle events, cancellation, token chunks
- `OllamaProvider.stream_generate`: Ollama streaming adapter

## Extension Points

- Add stream chunk types in `backend/core/interfaces.py`.
- Add provider-specific streaming by implementing `LLMProvider.stream_generate`.
- Add frontend rendering states in `ChatView` and `ChatComposer`.

## Future Improvements

- Persist partial assistant messages on cancellation.
- Add reconnect-safe generation ids.
- Expose token throughput in the frontend.
