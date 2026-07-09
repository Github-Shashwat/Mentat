from backend.memory.memory_store import MemoryStore
from backend.memory.models import ExpirationPolicy, MemoryRecord, MemorySource, MemoryType


class SemanticMemory:
    def __init__(self, store: MemoryStore) -> None:
        self._store = store

    def store_fact(
        self,
        title: str,
        content: str,
        metadata: dict[str, object] | None = None,
    ) -> MemoryRecord:
        return self._store.upsert(
            MemoryRecord(
                type=MemoryType.SEMANTIC,
                source=MemorySource.USER,
                title=title,
                content=content,
                metadata=metadata or {},
                expiration_policy=ExpirationPolicy.NEVER,
            )
        )
