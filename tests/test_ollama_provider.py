from __future__ import annotations

from typing import Any

import httpx
import pytest

from backend.core.interfaces import CancellationToken, ChatMessage, GenerationOptions, ModelInfo
from backend.llm.providers import OllamaProvider


class FakeStreamResponse:
    def __init__(self, status_code: int, lines: list[str], url: str) -> None:
        self.status_code = status_code
        self._lines = lines
        self.request = httpx.Request("POST", url)
        self.response = httpx.Response(status_code, request=self.request)

    async def __aenter__(self) -> FakeStreamResponse:
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        return None

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "error",
                request=self.request,
                response=self.response,
            )

    async def aiter_lines(self) -> Any:
        for line in self._lines:
            yield line


class FakeAsyncClient:
    calls: list[tuple[str, dict[str, Any]]] = []
    streams: dict[str, list[FakeStreamResponse]] = {}

    def __init__(self, *args: object, **kwargs: object) -> None:
        return None

    async def __aenter__(self) -> FakeAsyncClient:
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        return None

    async def get(self, url: str) -> httpx.Response:
        return httpx.Response(200, request=httpx.Request("GET", url))

    def stream(self, method: str, url: str, json: dict[str, Any]) -> FakeStreamResponse:
        api = url.rsplit("/", 1)[-1]
        self.calls.append((api, json))
        queue = self.streams[api]
        return queue.pop(0)


def model() -> ModelInfo:
    return ModelInfo(
        id="test",
        display_name="Test",
        provider="ollama",
        model="llama3.2",
        family="llama",
        context_length=4096,
        temperature=0.2,
        timeout_seconds=10,
    )


def messages() -> list[ChatMessage]:
    return [ChatMessage(role="user", content="Hello")]


@pytest.fixture(autouse=True)
def patch_client(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeAsyncClient.calls = []
    FakeAsyncClient.streams = {}
    monkeypatch.setattr("backend.llm.providers.httpx.AsyncClient", FakeAsyncClient)


@pytest.mark.asyncio
async def test_ollama_provider_uses_chat_api_when_available() -> None:
    FakeAsyncClient.streams = {
        "chat": [
            FakeStreamResponse(
                200,
                [
                    '{"message":{"content":"hel"},"done":false}',
                    '{"message":{"content":"lo"},"done":true}',
                ],
                "http://ollama/api/chat",
            )
        ]
    }
    provider = OllamaProvider("http://ollama", 10)

    output = await provider.generate(model(), messages(), GenerationOptions(), CancellationToken())

    assert output == "hello"
    assert FakeAsyncClient.calls[0][0] == "chat"
    assert FakeAsyncClient.calls[0][1]["messages"] == [{"role": "user", "content": "Hello"}]


@pytest.mark.asyncio
async def test_ollama_provider_falls_back_to_generate_after_chat_404() -> None:
    FakeAsyncClient.streams = {
        "chat": [FakeStreamResponse(404, [], "http://ollama/api/chat")],
        "generate": [
            FakeStreamResponse(
                200,
                [
                    '{"response":"hel","done":false}',
                    '{"response":"lo","done":true}',
                ],
                "http://ollama/api/generate",
            )
        ],
    }
    provider = OllamaProvider("http://ollama", 10)

    output = await provider.generate(model(), messages(), GenerationOptions(), CancellationToken())

    assert output == "hello"
    assert [call[0] for call in FakeAsyncClient.calls] == ["chat", "generate"]
    assert "prompt" in FakeAsyncClient.calls[1][1]


@pytest.mark.asyncio
async def test_ollama_provider_caches_generate_api_after_detection() -> None:
    FakeAsyncClient.streams = {
        "chat": [FakeStreamResponse(404, [], "http://ollama/api/chat")],
        "generate": [
            FakeStreamResponse(200, ['{"response":"one","done":true}'], "http://ollama/api/generate"),
            FakeStreamResponse(200, ['{"response":"two","done":true}'], "http://ollama/api/generate"),
        ],
    }
    provider = OllamaProvider("http://ollama", 10)

    first = await provider.generate(model(), messages(), GenerationOptions(), CancellationToken())
    second = await provider.generate(model(), messages(), GenerationOptions(), CancellationToken())

    assert first == "one"
    assert second == "two"
    assert [call[0] for call in FakeAsyncClient.calls] == ["chat", "generate", "generate"]
