from __future__ import annotations

from pathlib import Path

from backend.memory.models import KnowledgeEdge, KnowledgeGraph, KnowledgeNode


class KnowledgeBase:
    def __init__(self) -> None:
        self._graph = KnowledgeGraph()

    def graph(self) -> KnowledgeGraph:
        return self._graph

    def add_file(self, path: Path, technologies: list[str]) -> None:
        project_id = "project:sentinel-ai"
        file_id = f"file:{path.as_posix()}"
        self._upsert_node(KnowledgeNode(id=project_id, label="Sentinel AI", kind="project"))
        self._upsert_node(
            KnowledgeNode(
                id=file_id,
                label=path.name,
                kind="file",
                metadata={"path": str(path), "suffix": path.suffix},
            )
        )
        self._upsert_edge(KnowledgeEdge(source=project_id, target=file_id, relationship="contains"))
        for technology in technologies:
            tech_id = f"technology:{technology.lower()}"
            self._upsert_node(KnowledgeNode(id=tech_id, label=technology, kind="technology"))
            self._upsert_edge(KnowledgeEdge(source=file_id, target=tech_id, relationship="uses"))

    def _upsert_node(self, node: KnowledgeNode) -> None:
        self._graph.nodes = [existing for existing in self._graph.nodes if existing.id != node.id]
        self._graph.nodes.append(node)

    def _upsert_edge(self, edge: KnowledgeEdge) -> None:
        self._graph.edges = [
            existing
            for existing in self._graph.edges
            if not (
                existing.source == edge.source
                and existing.target == edge.target
                and existing.relationship == edge.relationship
            )
        ]
        self._graph.edges.append(edge)
