from __future__ import annotations

from backend.tools.base import Tool
from backend.tools.schemas import ToolMetadata


class ToolRegistry:
    def __init__(self, tools: list[Tool] | None = None) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools or []:
            self.register(tool)

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def list_tools(self, enabled_only: bool = False) -> list[ToolMetadata]:
        tools = [tool.metadata for tool in self._tools.values()]
        if enabled_only:
            return [tool for tool in tools if tool.enabled]
        return tools

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def require(self, name: str) -> Tool:
        tool = self.get(name)
        if tool is None:
            raise KeyError(f"Unknown tool: {name}")
        return tool
