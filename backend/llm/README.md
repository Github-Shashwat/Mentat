# LLM

## Responsibility

The LLM package keeps provider-specific model access separate from application behavior.

## Important Files

- `manager.py`: provider-independent chat and streaming orchestration
- `providers.py`: Ollama provider implementation

## Request Flow

`LLMManager` selects a model, asks `ContextBuilder` for messages, resolves the provider, and calls either `generate` or `stream_generate`.

## Extension Points

Implement the `LLMProvider` protocol and register the provider in `backend/core/container.py`.
