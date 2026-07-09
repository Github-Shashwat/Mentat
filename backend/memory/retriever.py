from backend.memory.embeddings import EmbeddingManager
from backend.memory.memory_store import MemoryStore
from backend.memory.models import MemorySearchRequest, MemorySearchResult


class RetrievalManager:
    def __init__(self, store: MemoryStore, embeddings: EmbeddingManager) -> None:
        self._store = store
        self._embeddings = embeddings

    async def retrieve(self, request: MemorySearchRequest) -> list[MemorySearchResult]:
        embedding = await self._embeddings.embed(request.query)
        return self._store.search(
            query_embedding=embedding,
            types=request.types,
            limit=request.limit,
            include_expired=request.include_expired,
        )
