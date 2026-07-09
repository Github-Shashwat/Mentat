from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.core.container import get_memory_manager
from backend.memory.manager import MemoryManager
from backend.memory.models import (
    IndexRequest,
    IndexStatus,
    KnowledgeGraph,
    MemoryRecord,
    MemorySearchRequest,
    MemorySearchResult,
)

memory_router = APIRouter(tags=["memory"])
MemoryManagerDep = Annotated[MemoryManager, Depends(get_memory_manager)]


@memory_router.get("/memory", response_model=list[MemoryRecord])
async def list_memory(memory: MemoryManagerDep) -> list[MemoryRecord]:
    return memory.list_memories()


@memory_router.post("/memory/search", response_model=list[MemorySearchResult])
async def search_memory(
    payload: MemorySearchRequest,
    memory: MemoryManagerDep,
) -> list[MemorySearchResult]:
    return await memory.search(payload)


@memory_router.post("/memory/index", response_model=IndexStatus)
async def index_memory(payload: IndexRequest, memory: MemoryManagerDep) -> IndexStatus:
    return await memory.index(payload)


@memory_router.get("/knowledge", response_model=list[MemoryRecord])
async def list_knowledge(memory: MemoryManagerDep) -> list[MemoryRecord]:
    return [record for record in memory.list_memories() if record.type == "knowledge"]


@memory_router.get("/knowledge/graph", response_model=KnowledgeGraph)
async def knowledge_graph(memory: MemoryManagerDep) -> KnowledgeGraph:
    return memory.graph()


@memory_router.get("/index/status", response_model=IndexStatus)
async def index_status(memory: MemoryManagerDep) -> IndexStatus:
    return memory.index_status()
