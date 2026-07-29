# Backend Core

## Responsibility

Core contains cross-cutting AI infrastructure: events, model registry, prompt loading, session management, context assembly, streaming lifecycle, and shared interfaces.

## Important Files

- `interfaces.py`: shared Pydantic models and provider protocols
- `context.py`: prompt and history assembly
- `streaming.py`: token lifecycle and cancellation
- `session.py`: persisted conversation sessions
- `registry.py`: model and tool metadata registries

## Request Flow

Routers and managers use core services to resolve models, build provider-ready messages, publish events, and persist session history.

## Extension Points

- Add shared schemas to `interfaces.py`.
- Add event names to `events.py`.
- Add prompt behavior to `prompts.py`.
