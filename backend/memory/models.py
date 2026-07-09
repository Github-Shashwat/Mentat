from __future__ import annotations

from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.tools.schemas import utc_now


class MemoryType(StrEnum):
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    KNOWLEDGE = "knowledge"


class MemorySource(StrEnum):
    TASK = "task"
    CONVERSATION = "conversation"
    DOCUMENT = "document"
    TOOL = "tool"
    USER = "user"
    SYSTEM = "system"


class ExpirationPolicy(StrEnum):
    NEVER = "never"
    TTL = "ttl"
    LOW_VALUE = "low_value"


class MemoryScore(BaseModel):
    importance: float = 0.5
    recency: float = 1.0
    frequency: float = 0.0
    similarity: float = 0.0

    @property
    def total(self) -> float:
        return (
            self.importance * 0.35
            + self.recency * 0.2
            + self.frequency * 0.15
            + self.similarity * 0.3
        )


class MemoryRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    type: MemoryType
    source: MemorySource
    title: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    embedding: list[float] = Field(default_factory=list)
    score: MemoryScore = Field(default_factory=MemoryScore)
    access_count: int = 0
    expiration_policy: ExpirationPolicy = ExpirationPolicy.TTL
    expires_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    def is_expired(self, now: datetime | None = None) -> bool:
        if self.expiration_policy == ExpirationPolicy.NEVER:
            return False
        if self.expires_at is not None and (now or utc_now()) >= self.expires_at:
            return True
        return self.expiration_policy == ExpirationPolicy.LOW_VALUE and self.score.importance < 0.15

    @classmethod
    def with_ttl(
        cls,
        *,
        type: MemoryType,
        source: MemorySource,
        title: str,
        content: str,
        days: int,
        metadata: dict[str, Any] | None = None,
        importance: float = 0.5,
    ) -> MemoryRecord:
        return cls(
            type=type,
            source=source,
            title=title,
            content=content,
            metadata=metadata or {},
            score=MemoryScore(importance=importance),
            expires_at=utc_now() + timedelta(days=days),
        )


class MemorySearchRequest(BaseModel):
    query: str
    types: list[MemoryType] | None = None
    limit: int = 8
    include_expired: bool = False


class MemorySearchResult(BaseModel):
    memory: MemoryRecord
    score: MemoryScore


class IndexRequest(BaseModel):
    path: str
    recursive: bool = True


class IndexStatus(BaseModel):
    indexed_files: int = 0
    skipped_files: int = 0
    failed_files: int = 0
    running: bool = False
    last_indexed_at: datetime | None = None
    errors: list[str] = Field(default_factory=list)


class KnowledgeNode(BaseModel):
    id: str
    label: str
    kind: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeEdge(BaseModel):
    source: str
    target: str
    relationship: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeGraph(BaseModel):
    nodes: list[KnowledgeNode] = Field(default_factory=list)
    edges: list[KnowledgeEdge] = Field(default_factory=list)
