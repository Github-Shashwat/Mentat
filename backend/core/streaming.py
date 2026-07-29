from __future__ import annotations

import time
from collections.abc import AsyncIterator

from backend.core.events import (
    GENERATION_CANCELLED,
    GENERATION_FINISHED,
    GENERATION_STARTED,
    TOKEN_GENERATED,
    Event,
    EventBus,
    event_bus,
)
from backend.core.interfaces import CancellationToken, StreamChunk
from backend.utils.logging import get_logger


class StreamingManager:
    """Tracks streaming lifecycles, cancellation tokens, and token events."""

    def __init__(self, events: EventBus = event_bus) -> None:
        self._events = events
        self._cancellations: dict[str, CancellationToken] = {}
        self._logger = get_logger(__name__)

    def create_token(self, generation_id: str) -> CancellationToken:
        """Create and register a cancellation token for a generation."""

        token = CancellationToken()
        self._cancellations[generation_id] = token
        return token

    def cancel(self, generation_id: str) -> None:
        """Request cancellation for a generation if it is still active."""

        token = self._cancellations.get(generation_id)
        if token is not None:
            token.cancel()

    async def stream(
        self,
        generation_id: str,
        session_id: str,
        model_id: str,
        source: AsyncIterator[str],
    ) -> AsyncIterator[StreamChunk]:
        """Wrap provider tokens with lifecycle events and structured stream chunks."""

        started = time.perf_counter()
        token_count = 0
        await self._events.publish(
            Event(
                name=GENERATION_STARTED,
                payload={"generation_id": generation_id, "session_id": session_id},
            )
        )
        yield StreamChunk(type="started", session_id=session_id, model_id=model_id)
        try:
            async for token in source:
                token_count += 1
                await self._events.publish(
                    Event(
                        name=TOKEN_GENERATED,
                        payload={"session_id": session_id, "model_id": model_id},
                    )
                )
                yield StreamChunk(
                    type="token", content=token, session_id=session_id, model_id=model_id
                )
            latency_ms = (time.perf_counter() - started) * 1000
            await self._events.publish(
                Event(
                    name=GENERATION_FINISHED,
                    payload={"session_id": session_id, "latency_ms": latency_ms},
                )
            )
            tokens_per_second = token_count / max((time.perf_counter() - started), 0.001)
            self._logger.info(
                "generation_finished",
                extra={
                    "session_id": session_id,
                    "model_id": model_id,
                    "latency_ms": round(latency_ms, 2),
                    "tokens_per_second": round(tokens_per_second, 2),
                },
            )
            yield StreamChunk(
                type="finished",
                session_id=session_id,
                model_id=model_id,
                latency_ms=latency_ms,
            )
        except Exception:
            await self._events.publish(
                Event(name=GENERATION_CANCELLED, payload={"session_id": session_id})
            )
            raise
        finally:
            self._cancellations.pop(generation_id, None)
