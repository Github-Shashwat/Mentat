from __future__ import annotations

import time
from collections.abc import AsyncIterator
from uuid import uuid4

from backend.core.context import ContextBuilder
from backend.core.events import MODEL_LOADED, Event, EventBus, event_bus
from backend.core.exceptions import GenerationCancelledError, ProviderUnavailableError
from backend.core.interfaces import (
    CancellationToken,
    ChatMessage,
    GenerationRequest,
    GenerationResult,
    LLMProvider,
    ModelInfo,
    StreamChunk,
)
from backend.core.registry import ModelRegistry
from backend.core.session import SessionManager
from backend.core.streaming import StreamingManager
from backend.utils.logging import get_logger


class LLMManager:
    """Coordinates model selection, context assembly, providers, and streaming."""

    def __init__(
        self,
        providers: dict[str, LLMProvider],
        model_registry: ModelRegistry,
        session_manager: SessionManager,
        context_builder: ContextBuilder,
        streaming_manager: StreamingManager,
        events: EventBus = event_bus,
    ) -> None:
        self._providers = providers
        self._models = model_registry
        self._sessions = session_manager
        self._context_builder = context_builder
        self._streaming = streaming_manager
        self._events = events
        self._logger = get_logger(__name__)

    async def list_models(self) -> list[ModelInfo]:
        """Return every configured model from the registry."""

        return self._models.list_models()

    async def selected_model(self) -> ModelInfo:
        """Return the currently selected default model."""

        return self._models.selected()

    async def select_model(self, model_id: str) -> ModelInfo:
        """Select a model by id and publish the model-loaded event."""

        model = await self._models.select(model_id)
        await self._events.publish(Event(name=MODEL_LOADED, payload={"model_id": model.id}))
        self._logger.info("model_loaded", extra={"model_id": model.id, "provider": model.provider})
        return model

    async def chat(self, request: GenerationRequest) -> GenerationResult:
        """Run a non-streaming chat completion and persist the exchange."""

        started = time.perf_counter()
        token = CancellationToken()
        session = await self._sessions.ensure_session(request.session_id)
        model = self._resolve_model(request.model_id)
        provider = self._resolve_provider(model)
        messages = self._context_builder.build(session, request.message)
        response = await provider.generate(model, messages, request.options, token)
        await self._sessions.append_message(
            session.id, ChatMessage(role="user", content=request.message)
        )
        await self._sessions.append_message(
            session.id, ChatMessage(role="assistant", content=response)
        )
        latency_ms = (time.perf_counter() - started) * 1000
        self._logger.info(
            "chat_completed", extra={"session_id": session.id, "latency_ms": round(latency_ms, 2)}
        )
        return GenerationResult(
            session_id=session.id,
            model_id=model.id,
            response=response,
            latency_ms=latency_ms,
        )

    async def stream_chat(
        self,
        request: GenerationRequest,
        generation_id: str | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """Stream a chat completion and persist the final assistant message."""

        generation_id = generation_id or str(uuid4())
        token = self._streaming.create_token(generation_id)
        session = await self._sessions.ensure_session(request.session_id)
        model = self._resolve_model(request.model_id)
        provider = self._resolve_provider(model)
        messages = self._context_builder.build(session, request.message)
        assistant_parts: list[str] = []
        stream = provider.stream_generate(model, messages, request.options, token)
        yield StreamChunk(type="session", session_id=session.id, model_id=model.id)
        try:
            async for chunk in self._streaming.stream(generation_id, session.id, model.id, stream):
                if chunk.type == "token":
                    assistant_parts.append(chunk.content)
                yield chunk
            await self._sessions.append_message(
                session.id, ChatMessage(role="user", content=request.message)
            )
            await self._sessions.append_message(
                session.id,
                ChatMessage(role="assistant", content="".join(assistant_parts)),
            )
        except GenerationCancelledError:
            yield StreamChunk(type="cancelled", session_id=session.id, model_id=model.id)
        except ProviderUnavailableError as exc:
            yield StreamChunk(
                type="error", content=str(exc), session_id=session.id, model_id=model.id
            )

    def cancel(self, generation_id: str) -> None:
        """Cancel an in-flight streaming generation by id."""

        self._streaming.cancel(generation_id)

    def _resolve_model(self, model_id: str | None) -> ModelInfo:
        return self._models.get(model_id) if model_id else self._models.selected()

    def _resolve_provider(self, model: ModelInfo) -> LLMProvider:
        provider = self._providers.get(model.provider)
        if provider is None:
            raise ProviderUnavailableError(f"No provider registered for {model.provider}")
        return provider
