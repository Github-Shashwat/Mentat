from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from backend.core.config import PROJECT_ROOT
from backend.memory.models import MemoryRecord, MemoryScore, MemorySearchResult, MemoryType
from backend.tools.schemas import utc_now


class MemoryStoreData(BaseModel):
    memories: list[MemoryRecord] = Field(default_factory=list)


class MemoryStore:
    def __init__(
        self,
        path: Path | None = None,
        chroma_path: Path | None = None,
        collection_name: str = "sentinel_memory",
    ) -> None:
        self._path = path or PROJECT_ROOT / "data" / "memory" / "memory.json"
        self._data = self._load()
        self._collection = self._load_chroma(chroma_path, collection_name)

    def _load(self) -> MemoryStoreData:
        if not self._path.exists():
            return MemoryStoreData()
        return MemoryStoreData.model_validate_json(self._path.read_text(encoding="utf-8"))

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(self._data.model_dump_json(indent=2), encoding="utf-8")

    def _load_chroma(self, chroma_path: Path | None, collection_name: str) -> Any | None:
        try:
            import chromadb
        except ImportError:
            return None
        path = chroma_path or PROJECT_ROOT / "data" / "memory" / "chroma"
        try:
            client = chromadb.PersistentClient(path=str(path))
            return client.get_or_create_collection(collection_name)
        except Exception:
            return None

    def upsert(self, memory: MemoryRecord) -> MemoryRecord:
        memory.updated_at = utc_now()
        existing = [record for record in self._data.memories if record.id != memory.id]
        existing.insert(0, memory)
        self._data.memories = existing
        self._save()
        if self._collection is not None and memory.embedding:
            self._collection.upsert(
                ids=[memory.id],
                documents=[memory.content],
                embeddings=[memory.embedding],
                metadatas=[self._metadata_for_chroma(memory)],
            )
        return memory

    def list_memories(self, include_expired: bool = False) -> list[MemoryRecord]:
        if include_expired:
            return self._data.memories
        return [memory for memory in self._data.memories if not memory.is_expired()]

    def search(
        self,
        query_embedding: list[float],
        types: list[MemoryType] | None,
        limit: int,
        include_expired: bool = False,
    ) -> list[MemorySearchResult]:
        memories = self.list_memories(include_expired=include_expired)
        if types is not None:
            allowed = set(types)
            memories = [memory for memory in memories if memory.type in allowed]
        results: list[MemorySearchResult] = []
        for memory in memories:
            similarity = cosine_similarity(query_embedding, memory.embedding)
            age_seconds = max((utc_now() - memory.updated_at).total_seconds(), 0.0)
            recency = 1.0 / (1.0 + age_seconds / 86400.0)
            frequency = min(memory.access_count / 10.0, 1.0)
            score = MemoryScore(
                importance=memory.score.importance,
                recency=recency,
                frequency=frequency,
                similarity=similarity,
            )
            results.append(MemorySearchResult(memory=memory, score=score))
        results.sort(key=lambda result: result.score.total, reverse=True)
        for result in results[:limit]:
            result.memory.access_count += 1
        self._save()
        return results[:limit]

    def expire_low_value(self) -> list[MemoryRecord]:
        expired = [memory for memory in self._data.memories if memory.is_expired()]
        self._data.memories = [memory for memory in self._data.memories if not memory.is_expired()]
        self._save()
        return expired

    def _metadata_for_chroma(self, memory: MemoryRecord) -> dict[str, str | int | float | bool]:
        return {
            "type": memory.type,
            "source": memory.source,
            "title": memory.title,
            "importance": memory.score.importance,
        }


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    length = min(len(left), len(right))
    dot = sum(left[index] * right[index] for index in range(length))
    left_norm = math.sqrt(sum(value * value for value in left[:length]))
    right_norm = math.sqrt(sum(value * value for value in right[:length]))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)
