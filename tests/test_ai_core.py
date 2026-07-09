from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from backend.core.context import ContextBuilder
from backend.core.events import EventBus
from backend.core.interfaces import (
    CancellationToken,
    ChatMessage,
    GenerationOptions,
    GenerationRequest,
    ModelInfo,
)
from backend.core.prompts import PromptManager
from backend.core.registry import ModelRegistry
from backend.core.session import SessionManager
from backend.core.streaming import StreamingManager
from backend.llm.manager import LLMManager


class MockProvider:
    name = "mock"

    async def is_available(self) -> bool:
        return True

    async def generate(
        self,
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
        cancellation_token: CancellationToken,
    ) -> str:
        return "mock response"

    async def stream_generate(
        self,
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
        cancellation_token: CancellationToken,
    ) -> AsyncIterator[str]:
        for token in ["mock", " ", "stream"]:
            if cancellation_token.cancelled:
                break
            yield token


def test_prompt_loading(tmp_path: Path) -> None:
    for name in ["system", "developer", "chat", "summarizer"]:
        (tmp_path / f"{name}.md").write_text(f"{name} prompt", encoding="utf-8")

    prompts = PromptManager(tmp_path).load_all()

    assert prompts.system == "system prompt"
    assert prompts.developer == "developer prompt"


@pytest.mark.asyncio
async def test_session_management_persists_and_restores(tmp_path: Path) -> None:
    manager = SessionManager(store_path=tmp_path / "sessions.json", events=EventBus())

    session = await manager.create_session("Research")
    await manager.append_message(session.id, ChatMessage(role="user", content="hello"))

    restored = SessionManager(store_path=tmp_path / "sessions.json", events=EventBus())

    assert restored.active_session_id() == session.id
    assert restored.get_session(session.id).messages[0].content == "hello"


@pytest.mark.asyncio
async def test_model_switching() -> None:
    registry = ModelRegistry(
        models=[
            ModelInfo(
                id="a",
                display_name="A",
                provider="mock",
                model="a",
                family="test",
                context_length=1000,
                temperature=0.1,
                timeout_seconds=10,
            ),
            ModelInfo(
                id="b",
                display_name="B",
                provider="mock",
                model="b",
                family="test",
                context_length=1000,
                temperature=0.1,
                timeout_seconds=10,
            ),
        ],
        default_model_id="a",
    )

    selected = await registry.select("b")

    assert selected.id == "b"
    assert registry.selected().id == "b"


@pytest.mark.asyncio
async def test_streaming_chat_with_mock_provider(tmp_path: Path) -> None:
    prompt_dir = tmp_path / "prompts"
    prompt_dir.mkdir()
    for name in ["system", "developer", "chat", "summarizer"]:
        (prompt_dir / f"{name}.md").write_text(f"{name} prompt", encoding="utf-8")

    model = ModelInfo(
        id="mock-model",
        display_name="Mock",
        provider="mock",
        model="mock",
        family="test",
        context_length=1000,
        temperature=0.1,
        timeout_seconds=10,
    )
    sessions = SessionManager(store_path=tmp_path / "sessions.json", events=EventBus())
    manager = LLMManager(
        providers={"mock": MockProvider()},
        model_registry=ModelRegistry(models=[model], default_model_id=model.id),
        session_manager=sessions,
        context_builder=ContextBuilder(PromptManager(prompt_dir)),
        streaming_manager=StreamingManager(events=EventBus()),
        events=EventBus(),
    )

    chunks = [
        chunk
        async for chunk in manager.stream_chat(
            GenerationRequest(message="hello", model_id="mock-model")
        )
    ]

    assert "".join(chunk.content for chunk in chunks if chunk.type == "token") == "mock stream"
    assert sessions.list_sessions()[0].messages[-1].content == "mock stream"
