from __future__ import annotations

from pathlib import Path

import pytest

from backend.memory.embeddings import EmbeddingConfig, EmbeddingManager
from backend.memory.manager import MemoryManager
from backend.memory.models import (
    IndexRequest,
    MemoryRecord,
    MemorySearchRequest,
    MemorySource,
    MemoryType,
)
from backend.tasks.task import TaskRecord
from backend.tools.schemas import (
    ToolExecutionRecord,
    ToolExecutionRequest,
    ToolExecutionStatus,
    utc_now,
)
from backend.workflows.executor import WorkflowEngine


class MemoryFakeToolManager:
    async def execute(self, request: ToolExecutionRequest) -> ToolExecutionRecord:
        return ToolExecutionRecord(
            tool=request.tool,
            status=ToolExecutionStatus.SUCCESS,
            started_at=utc_now(),
            finished_at=utc_now(),
            duration_ms=1,
            input=request.input,
            output={"ok": True},
        )


def memory_manager(tmp_path: Path) -> MemoryManager:
    config = tmp_path / "memory.yaml"
    config.write_text(
        "\n".join(
            [
                f"store_path: {tmp_path / 'memory.json'}",
                f"chroma_path: {tmp_path / 'chroma'}",
                "collection_name: test_memory",
                "default_expiration_days: 30",
                "working_memory_limit: 10",
            ]
        ),
        encoding="utf-8",
    )
    return MemoryManager(config)


def test_local_embedding_generation_is_stable() -> None:
    embeddings = EmbeddingManager(
        EmbeddingConfig(provider="local", dimensions=16, fallback_to_local=True)
    )

    first = embeddings.local_embedding("python project")
    second = embeddings.local_embedding("python project")

    assert first == second
    assert len(first) == 16


@pytest.mark.asyncio
async def test_memory_retrieval_ranking(tmp_path: Path) -> None:
    manager = memory_manager(tmp_path)
    await manager.store_memory(
        MemoryRecord.with_ttl(
            type=MemoryType.SEMANTIC,
            source=MemorySource.USER,
            title="Python preference",
            content="User prefers Python and FastAPI projects.",
            days=30,
            importance=0.9,
        )
    )
    await manager.store_memory(
        MemoryRecord.with_ttl(
            type=MemoryType.SEMANTIC,
            source=MemorySource.USER,
            title="Travel note",
            content="A note about train schedules.",
            days=30,
            importance=0.2,
        )
    )

    results = await manager.search(MemorySearchRequest(query="FastAPI Python", limit=2))

    assert results[0].memory.title == "Python preference"
    assert results[0].score.similarity > 0


@pytest.mark.asyncio
async def test_incremental_indexing_skips_unchanged_files(tmp_path: Path) -> None:
    document = tmp_path / "notes.md"
    document.write_text("# Notes\nPython FastAPI", encoding="utf-8")
    manager = memory_manager(tmp_path)

    first = await manager.index(IndexRequest(path=str(tmp_path), recursive=True))
    second = await manager.index(IndexRequest(path=str(tmp_path), recursive=True))

    assert first.indexed_files >= 1
    assert second.skipped_files >= 1


@pytest.mark.asyncio
async def test_knowledge_graph_created_from_indexed_files(tmp_path: Path) -> None:
    source = tmp_path / "app.py"
    source.write_text("print('hello')", encoding="utf-8")
    manager = memory_manager(tmp_path)

    await manager.index(IndexRequest(path=str(source)))
    graph = manager.graph()

    assert any(node.kind == "file" for node in graph.nodes)
    assert any(edge.relationship == "uses" for edge in graph.edges)


@pytest.mark.asyncio
async def test_planner_stores_completed_task_memory(tmp_path: Path) -> None:
    manager = memory_manager(tmp_path)
    engine = WorkflowEngine.create(MemoryFakeToolManager(), memory=manager)
    task = TaskRecord(goal="Show git status")

    result = await engine.run(task)
    memories = manager.list_memories()

    assert result.metadata["memory_context"] == []
    assert any(memory.type == MemoryType.EPISODIC for memory in memories)
