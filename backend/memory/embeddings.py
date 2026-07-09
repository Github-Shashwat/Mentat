from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import httpx
import yaml
from pydantic import BaseModel

from backend.core.config import CONFIG_DIR


class EmbeddingConfig(BaseModel):
    provider: str = "ollama"
    model: str = "nomic-embed-text"
    base_url: str = "http://127.0.0.1:11434"
    timeout_seconds: float = 30
    fallback_to_local: bool = True
    dimensions: int = 64


def load_embedding_config(path: Path | None = None) -> EmbeddingConfig:
    config_path = path or CONFIG_DIR / "embeddings.yaml"
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    return EmbeddingConfig.model_validate(raw or {})


class EmbeddingManager:
    def __init__(self, config: EmbeddingConfig | None = None) -> None:
        self._config = config or load_embedding_config()

    async def embed(self, text: str) -> list[float]:
        if self._config.provider == "ollama":
            try:
                async with httpx.AsyncClient(timeout=self._config.timeout_seconds) as client:
                    response = await client.post(
                        f"{self._config.base_url.rstrip('/')}/api/embeddings",
                        json={"model": self._config.model, "prompt": text},
                    )
                response.raise_for_status()
                payload: dict[str, Any] = response.json()
                embedding = payload.get("embedding", [])
                if isinstance(embedding, list) and all(
                    isinstance(value, int | float) for value in embedding
                ):
                    return [float(value) for value in embedding]
            except httpx.HTTPError:
                if not self._config.fallback_to_local:
                    raise
        return self.local_embedding(text)

    def local_embedding(self, text: str) -> list[float]:
        vector = [0.0 for _ in range(self._config.dimensions)]
        for token in text.lower().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:2], "big") % self._config.dimensions
            vector[index] += 1.0
        norm = sum(value * value for value in vector) ** 0.5 or 1.0
        return [value / norm for value in vector]
