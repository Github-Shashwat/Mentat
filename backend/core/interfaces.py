from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any, Literal, Protocol
from uuid import uuid4

from pydantic import BaseModel, Field

Role = Literal["system", "developer", "user", "assistant", "tool"]


class ChatMessage(BaseModel):
    role: Role
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PromptBundle(BaseModel):
    system: str
    developer: str
    chat: str
    summarizer: str


class ModelInfo(BaseModel):
    id: str
    display_name: str
    provider: str = "ollama"
    model: str
    family: str
    context_length: int
    temperature: float
    timeout_seconds: float
    enabled: bool = True
    description: str = ""


class RuntimeConfig(BaseModel):
    default_provider: str = "ollama"
    default_model: str
    ollama_base_url: str = "http://127.0.0.1:11434"
    request_timeout_seconds: float = 60.0
    session_store_path: str = "data/sessions.json"


class GenerationOptions(BaseModel):
    temperature: float | None = None
    context_length: int | None = None
    timeout_seconds: float | None = None


class GenerationRequest(BaseModel):
    message: str
    session_id: str | None = None
    model_id: str | None = None
    options: GenerationOptions = Field(default_factory=GenerationOptions)


class GenerationResult(BaseModel):
    session_id: str
    model_id: str
    response: str
    latency_ms: float


class ConversationSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    messages: list[ChatMessage] = Field(default_factory=list)
    active_model_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SessionCreateRequest(BaseModel):
    title: str | None = None


class SessionListResponse(BaseModel):
    sessions: list[ConversationSession]
    active_session_id: str | None


class ModelSelectRequest(BaseModel):
    model_id: str


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]
    permissions: list[str]
    version: str
    enabled: bool = True


class StreamChunk(BaseModel):
    type: Literal["token", "started", "finished", "cancelled", "error", "session", "model"]
    content: str = ""
    session_id: str | None = None
    model_id: str | None = None
    latency_ms: float | None = None


class LLMProvider(Protocol):
    name: str

    async def is_available(self) -> bool: ...

    async def generate(
        self,
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
        cancellation_token: CancellationToken,
    ) -> str: ...

    def stream_generate(
        self,
        model: ModelInfo,
        messages: list[ChatMessage],
        options: GenerationOptions,
        cancellation_token: CancellationToken,
    ) -> AsyncIterator[str]: ...


class CancellationToken:
    def __init__(self) -> None:
        self._cancelled = False

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def cancel(self) -> None:
        self._cancelled = True
