from typing import Any

from pydantic import BaseModel, Field

from backend.tools.schemas import ToolExecutionStatus


class ToolResult(BaseModel):
    status: ToolExecutionStatus
    output: Any | None = None
    errors: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
