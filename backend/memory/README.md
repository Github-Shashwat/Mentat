# Memory

## Responsibility

Memory stores durable context, retrieves relevant records, indexes local files, and exposes the knowledge graph.

## Important Files

- `manager.py`: memory facade
- `memory_store.py`: persistence and vector collection integration
- `retriever.py`: ranked memory search
- `indexer.py`: file indexing
- `knowledge_base.py`: graph model
- `summarizer.py`: task and conversation summaries

## Request Flow

API and task code call `MemoryManager`, which delegates to stores, embeddings, retrieval, indexing, and graph services.

## Extension Points

Add file formats in `indexer.py`, ranking behavior in `retriever.py`, and graph relationships in `knowledge_base.py`.
