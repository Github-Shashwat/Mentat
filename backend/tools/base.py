from __future__ import annotations

from abc import ABC, abstractmethod

from backend.tools.results import ToolResult
from backend.tools.schemas import PermissionRequirement, ToolExecutionRequest, ToolMetadata
from backend.tools.tool_context import ToolContext


class Tool(ABC):
    metadata: ToolMetadata

    @property
    def name(self) -> str:
        return self.metadata.name

    def required_permissions(self, request: ToolExecutionRequest) -> list[PermissionRequirement]:
        return self.metadata.permissions

    @abstractmethod
    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        """Execute a validated tool request."""
