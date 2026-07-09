from backend.memory.memory_store import MemoryStore
from backend.memory.models import MemoryRecord, MemorySource, MemoryType


class EpisodicMemory:
    def __init__(self, store: MemoryStore, default_ttl_days: int) -> None:
        self._store = store
        self._ttl = default_ttl_days

    def store_task(self, title: str, content: str, metadata: dict[str, object]) -> MemoryRecord:
        return self._store.upsert(
            MemoryRecord.with_ttl(
                type=MemoryType.EPISODIC,
                source=MemorySource.TASK,
                title=title,
                content=content,
                days=self._ttl,
                metadata=metadata,
                importance=0.7,
            )
        )
