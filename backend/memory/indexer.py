from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from backend.core.config import PROJECT_ROOT
from backend.memory.embeddings import EmbeddingManager
from backend.memory.knowledge_base import KnowledgeBase
from backend.memory.memory_store import MemoryStore
from backend.memory.models import IndexStatus, MemoryRecord, MemorySource, MemoryType
from backend.tools.schemas import utc_now

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".md",
    ".txt",
    ".docx",
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".json",
    ".csv",
}


class Indexer:
    def __init__(
        self,
        store: MemoryStore,
        embeddings: EmbeddingManager,
        knowledge: KnowledgeBase,
    ) -> None:
        self._store = store
        self._embeddings = embeddings
        self._knowledge = knowledge
        self._status = IndexStatus()
        self._fingerprints: dict[str, str] = {}

    def status(self) -> IndexStatus:
        return self._status

    async def index_path(self, path: str, recursive: bool = True) -> IndexStatus:
        root = Path(path)
        if not root.is_absolute():
            root = PROJECT_ROOT / root
        self._status = IndexStatus(running=True)
        candidates = self._candidates(root, recursive)
        for candidate in candidates:
            try:
                fingerprint = self._fingerprint(candidate)
                if self._fingerprints.get(str(candidate)) == fingerprint:
                    self._status.skipped_files += 1
                    continue
                text = self._read_text(candidate)
                embedding = await self._embeddings.embed(text)
                memory = MemoryRecord.with_ttl(
                    type=MemoryType.KNOWLEDGE,
                    source=MemorySource.DOCUMENT,
                    title=candidate.name,
                    content=text[:20000],
                    days=365,
                    metadata={"path": str(candidate), "fingerprint": fingerprint},
                    importance=0.55,
                )
                memory.embedding = embedding
                self._store.upsert(memory)
                self._knowledge.add_file(candidate, self._detect_technologies(candidate))
                self._fingerprints[str(candidate)] = fingerprint
                self._status.indexed_files += 1
            except Exception as exc:
                self._status.failed_files += 1
                self._status.errors.append(f"{candidate}: {exc}")
        self._status.running = False
        self._status.last_indexed_at = utc_now()
        return self._status

    def _candidates(self, root: Path, recursive: bool) -> list[Path]:
        if root.is_file():
            return [root] if root.suffix.lower() in SUPPORTED_EXTENSIONS else []
        iterator = root.rglob("*") if recursive else root.glob("*")
        return [
            path
            for path in iterator
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
        ]

    def _fingerprint(self, path: Path) -> str:
        stat = path.stat()
        payload = f"{path}:{stat.st_mtime_ns}:{stat.st_size}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _read_text(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix in {".md", ".txt", ".py", ".js", ".ts", ".tsx"}:
            return path.read_text(encoding="utf-8", errors="replace")
        if suffix == ".json":
            return json.dumps(json.loads(path.read_text(encoding="utf-8")), indent=2)
        if suffix == ".csv":
            with path.open("r", encoding="utf-8", newline="") as handle:
                return "\n".join(",".join(row) for row in csv.reader(handle))
        if suffix == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if suffix == ".docx":
            from docx import Document

            document = Document(str(path))
            return "\n".join(paragraph.text for paragraph in document.paragraphs)
        return ""

    def _detect_technologies(self, path: Path) -> list[str]:
        suffix_map = {
            ".py": "Python",
            ".js": "JavaScript",
            ".ts": "TypeScript",
            ".tsx": "React",
            ".json": "JSON",
            ".csv": "CSV",
            ".md": "Markdown",
            ".pdf": "PDF",
            ".docx": "DOCX",
        }
        value = suffix_map.get(path.suffix.lower())
        return [value] if value is not None else []
