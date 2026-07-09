from __future__ import annotations

import asyncio
from pathlib import Path

from pydantic import BaseModel, Field

from backend.core.config import PROJECT_ROOT


class ToolContext(BaseModel):
    execution_id: str
    working_directory: Path = PROJECT_ROOT
    allowed_paths: list[Path] = Field(default_factory=lambda: [PROJECT_ROOT])
    cancellation_event: asyncio.Event = Field(default_factory=asyncio.Event)

    model_config = {"arbitrary_types_allowed": True}

    def resolve_path(self, value: str | Path) -> Path:
        path = Path(value)
        if not path.is_absolute():
            path = self.working_directory / path
        return path.resolve()
