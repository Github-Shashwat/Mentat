# Memory

## Purpose

Mentat memory stores durable context that is separate from chat history. It supports planning context, semantic retrieval, file indexing, and knowledge graph exploration.

## Architecture

`MemoryManager` coordinates embeddings, stores, retrieval, indexing, summarization, and graph access. Memory records are persisted locally and may be indexed into ChromaDB for vector retrieval.

## Request Flow

```mermaid
flowchart LR
  Request["Memory API Request"] --> Manager["MemoryManager"]
  Manager --> Store["MemoryStore"]
  Manager --> Embeddings["EmbeddingManager"]
  Manager --> Retriever["RetrievalManager"]
  Manager --> Indexer["Indexer"]
  Indexer --> Graph["KnowledgeBase"]
  Retriever --> Results["Ranked Results"]
```

## Important Classes

- `MemoryManager`: public facade used by API and planner
- `MemoryStore`: persistence and vector collection integration
- `EmbeddingManager`: Ollama embeddings with local fallback
- `RetrievalManager`: ranking by importance, recency, frequency, similarity
- `Indexer`: recursive file indexing
- `KnowledgeBase`: graph nodes and edges
- `MemorySummarizer`: task and conversation compression

## Extension Points

- Add memory types in `backend/memory/models.py`.
- Tune retrieval in `backend/memory/retriever.py`.
- Add indexable file formats in `backend/memory/indexer.py`.
- Expand graph relationships in `backend/memory/knowledge_base.py`.

## Future Improvements

- Persist graph state across process restarts.
- Add memory import/export.
- Add scheduled consolidation.
- Add source-level permissions for indexed files.
