from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Literal

import httpx

from backend.core.exceptions import GenerationCancelledError, ProviderUnavailableError
from backend.core.interfaces import CancellationToken, ChatMessage, GenerationOptions, ModelInfo
from backend.utils.logging import get_logger


class OllamaProvider:
    """Local Ollama provider for chat and token streaming."""

    name = "ollama"

    def __init__(self, base_url: str, timeout_seconds: float) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._detected_api: Literal["chat", "generate"] | None = None
        self._logger = get_logger(__name__)

    async def is_available(self) -> bool:
        """Return whether the configured Ollama server responds to `/api/tags`."""

        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.get(f"{self._base_url}/api/tags")
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def generate(
        self,
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
        cancellation_token: CancellationToken,
    ) -> str:
        """Collect a streamed Ollama response into one text result."""

        parts: list[str] = []
        async for token in self.stream_generate(model, messages, options, cancellation_token):
            parts.append(token)
        return "".join(parts)

    async def stream_generate(
        self,
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
        cancellation_token: CancellationToken,
    ) -> AsyncIterator[str]:
        """Yield text tokens from Ollama using chat API with generate fallback."""

        if not await self.is_available():
            raise ProviderUnavailableError("Ollama is not running at the configured base URL")

        timeout = (
            options.timeout_seconds
            if options.timeout_seconds is not None
            else model.timeout_seconds
        )

        preferred_api: Literal["chat", "generate"] = self._detected_api or "chat"
        try:
            async for token in self._stream_with_api(
                api=preferred_api,
                model=model,
                messages=messages,
                options=options,
                cancellation_token=cancellation_token,
                timeout=timeout,
            ):
                yield token
        except httpx.HTTPStatusError as exc:
            if preferred_api == "chat" and exc.response.status_code == 404:
                self._detected_api = "generate"
                self._logger.info("ollama_api_fallback", extra={"api": "generate"})
                async for token in self._stream_with_api(
                    api="generate",
                    model=model,
                    messages=messages,
                    options=options,
                    cancellation_token=cancellation_token,
                    timeout=timeout,
                ):
                    yield token
                return
            self._logger.error(
                "ollama_http_error",
                extra={"status_code": exc.response.status_code, "error": str(exc)},
            )
            raise ProviderUnavailableError("Ollama returned an error") from exc
        except httpx.HTTPError as exc:
            self._logger.error("ollama_connection_error", extra={"error": str(exc)})
            raise ProviderUnavailableError("Unable to communicate with Ollama") from exc

    async def _stream_with_api(
        self,
        api: Literal["chat", "generate"],
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
        cancellation_token: CancellationToken,
        timeout: float,
    ) -> AsyncIterator[str]:
        payload = self._payload_for_api(api, model, messages, options)
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout)) as client:
            async with client.stream(
                "POST",
                f"{self._base_url}/api/{api}",
                json=payload,
            ) as response:
                response.raise_for_status()
                self._detected_api = api
                async for line in response.aiter_lines():
                    if cancellation_token.cancelled:
                        raise GenerationCancelledError("Generation cancelled")
                    if not line:
                        continue
                    token, done = self._normalize_stream_chunk(api, line)
                    if token:
                        yield token
                    if done:
                        break

    def _payload_for_api(
        self,
        api: Literal["chat", "generate"],
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
    ) -> dict[str, object]:
        option_payload = {
            "temperature": options.temperature
            if options.temperature is not None
            else model.temperature,
            "num_ctx": options.context_length
            if options.context_length is not None
            else model.context_length,
        }
        if api == "chat":
            return {
                "model": model.model,
                "messages": [
                    {"role": message.role, "content": message.content} for message in messages
                ],
                "stream": True,
                "options": option_payload,
            }
        return {
            "model": model.model,
            "prompt": self._messages_to_prompt(messages),
            "stream": True,
            "options": option_payload,
        }

    def _normalize_stream_chunk(
        self,
        api: Literal["chat", "generate"],
        line: str,
    ) -> tuple[str, bool]:
        chunk = json.loads(line)
        if not isinstance(chunk, dict):
            return "", False
        done = chunk.get("done") is True
        if api == "chat":
            message = chunk.get("message", {})
            if isinstance(message, dict):
                content = message.get("content", "")
                return (content, done) if isinstance(content, str) else ("", done)
            return "", done
        response = chunk.get("response", "")
        return (response, done) if isinstance(response, str) else ("", done)

    def _messages_to_prompt(self, messages: list[ChatMessage]) -> str:
        return "\n".join(
            f"{message.role.upper()}: {message.content}" for message in messages
        )
