from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from backend.core.config import CONFIG_DIR, PROJECT_ROOT
from backend.core.events import (
    INDEX_COMPLETED,
    KNOWLEDGE_INDEXED,
    MEMORY_CREATED,
    MEMORY_EXPIRED,
    MEMORY_RETRIEVED,
    Event,
    EventBus,
    event_bus,
)
from backend.memory.embeddings import EmbeddingManager
from backend.memory.episodic_memory import EpisodicMemory
from backend.memory.indexer import Indexer
from backend.memory.knowledge_base import KnowledgeBase
from backend.memory.memory_store import MemoryStore
from backend.memory.models import (
    IndexRequest,
    IndexStatus,
    KnowledgeGraph,
    MemoryRecord,
    MemorySearchRequest,
    MemorySearchResult,
)
from backend.memory.retriever import RetrievalManager
from backend.memory.semantic_memory import SemanticMemory
from backend.memory.summarizer import MemorySummarizer
from backend.memory.working_memory import WorkingMemory
from backend.tasks.task import TaskRecord


class MemoryManager:
    """Facade for persistent memory, retrieval, indexing, and knowledge graph access."""

    def __init__(self, config_path: Path | None = None, events: EventBus = event_bus) -> None:
        config = self._load_config(config_path)
        store_path = self._project_path(str(config.get("store_path", "data/memory/memory.json")))
        chroma_path = self._project_path(str(config.get("chroma_path", "data/memory/chroma")))
        self._events = events
        self.embeddings = EmbeddingManager()
        self.store = MemoryStore(
            path=store_path,
            chroma_path=chroma_path,
            collection_name=str(config.get("collection_name", "mentat_memory")),
        )
        self.working = WorkingMemory(limit=int(config.get("working_memory_limit", 50)))
        self.episodic = EpisodicMemory(self.store, int(config.get("default_expiration_days", 180)))
        self.semantic = SemanticMemory(self.store)
        self.knowledge = KnowledgeBase()
        self.retriever = RetrievalManager(self.store, self.embeddings)
        self.summarizer = MemorySummarizer()
        self.indexer = Indexer(self.store, self.embeddings, self.knowledge)

    async def search(self, request: MemorySearchRequest) -> list[MemorySearchResult]:
        """Search memory using ranking signals and optional vector similarity."""

        results = await self.retriever.retrieve(request)
        await self._events.publish(
            Event(name=MEMORY_RETRIEVED, payload={"query": request.query, "count": len(results)})
        )
        return results

    async def relevant_for_planning(self, goal: str) -> list[MemorySearchResult]:
        """Retrieve memories likely to help plan a goal."""

        return await self.search(MemorySearchRequest(query=goal, limit=6))

    async def store_memory(self, memory: MemoryRecord) -> MemoryRecord:
        """Embed and persist a memory record."""

        memory.embedding = await self.embeddings.embed(memory.content)
        stored = self.store.upsert(memory)
        await self._events.publish(Event(name=MEMORY_CREATED, payload={"memory_id": stored.id}))
        return stored

    async def store_completed_task(self, task: TaskRecord) -> MemoryRecord:
        """Summarize a completed task into episodic memory."""

        content = self.summarizer.summarize_task(task)
        memory = self.episodic.store_task(
            title=f"Task: {task.goal}",
            content=content,
            metadata={
                "task_id": task.id,
                "status": task.status,
                "workflow": task.plan.workflow if task.plan else "unknown",
            },
        )
        memory.embedding = await self.embeddings.embed(memory.content)
        stored = self.store.upsert(memory)
        await self._events.publish(Event(name=MEMORY_CREATED, payload={"memory_id": stored.id}))
        return stored

    async def index(self, request: IndexRequest) -> IndexStatus:
        """Index files into memory and update the knowledge graph."""

        status = await self.indexer.index_path(request.path, request.recursive)
        await self._events.publish(
            Event(name=KNOWLEDGE_INDEXED, payload=status.model_dump(mode="json"))
        )
        await self._events.publish(
            Event(name=INDEX_COMPLETED, payload=status.model_dump(mode="json"))
        )
        return status

    def graph(self) -> KnowledgeGraph:
        """Return the current in-memory knowledge graph snapshot."""

        return self.knowledge.graph()

    def list_memories(self) -> list[MemoryRecord]:
        """Return all persisted memory records."""

        return self.store.list_memories()

    def index_status(self) -> IndexStatus:
        """Return the latest indexing status."""

        return self.indexer.status()

    async def consolidate(self) -> list[MemoryRecord]:
        """Expire low-value memories and publish expiration events."""

        expired = self.store.expire_low_value()
        for memory in expired:
            await self._events.publish(Event(name=MEMORY_EXPIRED, payload={"memory_id": memory.id}))
        return expired

    def _load_config(self, path: Path | None) -> dict[str, Any]:
        config_path = path or CONFIG_DIR / "memory.yaml"
        if not config_path.exists():
            return {}
        loaded = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        return loaded if isinstance(loaded, dict) else {}

    def _project_path(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else PROJECT_ROOT / path
