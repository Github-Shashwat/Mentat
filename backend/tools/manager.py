from backend.tools.builtins import builtin_tools
from backend.tools.executor import ToolExecutor
from backend.tools.permissions import PermissionEngine
from backend.tools.registry import ToolRegistry
from backend.tools.schemas import ToolExecutionRecord, ToolExecutionRequest, ToolMetadata


class ToolManager:
    def __init__(self) -> None:
        self.registry = ToolRegistry(builtin_tools())
        self.executor = ToolExecutor(self.registry, PermissionEngine())

    def list_tools(self) -> list[ToolMetadata]:
        return self.registry.list_tools()

    def get_tool(self, name: str) -> ToolMetadata:
        return self.registry.require(name).metadata

    async def execute(self, request: ToolExecutionRequest) -> ToolExecutionRecord:
        return await self.executor.execute(request)

    def history(self) -> list[ToolExecutionRecord]:
        return self.executor.history()
