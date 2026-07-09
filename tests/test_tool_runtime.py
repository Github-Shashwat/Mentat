from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from backend.tools.base import Tool
from backend.tools.builtins import (
    BrowserTool,
    DocumentTool,
    FilesystemTool,
    GitTool,
    NotificationTool,
    PythonTool,
    TerminalTool,
)
from backend.tools.executor import ToolExecutor
from backend.tools.permissions import PermissionEngine
from backend.tools.registry import ToolRegistry
from backend.tools.results import ToolResult
from backend.tools.schemas import (
    PermissionRequirement,
    RiskLevel,
    ToolExecutionRequest,
    ToolExecutionStatus,
    ToolMetadata,
)
from backend.tools.tool_context import ToolContext


def executor_for(tool: Tool, root: Path) -> ToolExecutor:
    return ToolExecutor(ToolRegistry([tool]), PermissionEngine([root]))


@pytest.mark.asyncio
async def test_filesystem_tool_reads_writes_lists_and_denies_delete_without_approval(
    tmp_path: Path,
) -> None:
    executor = executor_for(FilesystemTool(), tmp_path)
    write = await executor.execute(
        ToolExecutionRequest(
            tool="filesystem",
            input={"action": "write", "path": "notes.txt", "content": "hello"},
            working_directory=str(tmp_path),
        )
    )
    read = await executor.execute(
        ToolExecutionRequest(
            tool="filesystem",
            input={"action": "read", "path": "notes.txt"},
            working_directory=str(tmp_path),
        )
    )
    denied = await executor.execute(
        ToolExecutionRequest(
            tool="filesystem",
            input={"action": "delete", "target": "notes.txt"},
            working_directory=str(tmp_path),
        )
    )

    assert write.status == ToolExecutionStatus.SUCCESS
    assert read.output == "hello"
    assert denied.status == ToolExecutionStatus.DENIED


@pytest.mark.asyncio
async def test_filesystem_tool_blocks_paths_outside_allowed_root(tmp_path: Path) -> None:
    executor = executor_for(FilesystemTool(), tmp_path / "allowed")
    record = await executor.execute(
        ToolExecutionRequest(
            tool="filesystem",
            input={"action": "read", "path": str(tmp_path / "outside.txt")},
            working_directory=str(tmp_path),
        )
    )

    assert record.status == ToolExecutionStatus.DENIED


@pytest.mark.asyncio
async def test_git_tool_uses_common_executor_with_mocked_process(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_process(
        command: str | list[str],
        cwd: Path,
        timeout_seconds: float,
        shell: bool = False,
    ) -> ToolResult:
        return ToolResult(
            status=ToolExecutionStatus.SUCCESS,
            output={"stdout": " M file.py", "stderr": "", "exit_code": 0, "command": command},
        )

    monkeypatch.setattr("backend.tools.builtins.run_process", fake_process)
    executor = executor_for(GitTool(), tmp_path)

    record = await executor.execute(
        ToolExecutionRequest(
            tool="git",
            input={"action": "status", "directory": "."},
            working_directory=str(tmp_path),
        )
    )

    assert record.status == ToolExecutionStatus.SUCCESS
    assert isinstance(record.output, dict)
    assert record.output["stdout"] == " M file.py"


@pytest.mark.asyncio
async def test_terminal_requires_approval(tmp_path: Path) -> None:
    executor = executor_for(TerminalTool(), tmp_path)
    record = await executor.execute(
        ToolExecutionRequest(
            tool="terminal",
            input={"command": "echo hello"},
            working_directory=str(tmp_path),
        )
    )

    assert record.status == ToolExecutionStatus.DENIED


@pytest.mark.asyncio
async def test_python_tool_executes_with_approval(tmp_path: Path) -> None:
    executor = executor_for(PythonTool(), tmp_path)
    record = await executor.execute(
        ToolExecutionRequest(
            tool="python",
            input={"code": "print('hello')"},
            approved=True,
            working_directory=str(tmp_path),
        )
    )

    assert record.status == ToolExecutionStatus.SUCCESS
    assert isinstance(record.output, dict)
    assert "hello" in record.output["stdout"]


@pytest.mark.asyncio
async def test_browser_tool_can_be_mocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeLocator:
        async def inner_text(self) -> str:
            return "Example Domain"

    class FakePage:
        url = "https://example.com"

        async def goto(self, url: str) -> None:
            self.url = url

        def locator(self, selector: str) -> FakeLocator:
            return FakeLocator()

    class FakeBrowser:
        async def new_page(self) -> FakePage:
            return FakePage()

        async def close(self) -> None:
            return None

    class FakeChromium:
        async def launch(self, headless: bool = True) -> FakeBrowser:
            return FakeBrowser()

    class FakePlaywright:
        chromium = FakeChromium()

        async def __aenter__(self) -> FakePlaywright:
            return self

        async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
            return None

    monkeypatch.setattr("playwright.async_api.async_playwright", lambda: FakePlaywright())
    executor = executor_for(BrowserTool(), tmp_path)
    record = await executor.execute(
        ToolExecutionRequest(
            tool="browser",
            input={"action": "extract_text", "url": "https://example.com"},
            approved=True,
            working_directory=str(tmp_path),
        )
    )

    assert record.status == ToolExecutionStatus.SUCCESS
    assert record.output == "Example Domain"


@pytest.mark.asyncio
async def test_document_tool_reads_markdown(tmp_path: Path) -> None:
    document = tmp_path / "doc.md"
    document.write_text("# Title", encoding="utf-8")
    executor = executor_for(DocumentTool(), tmp_path)

    record = await executor.execute(
        ToolExecutionRequest(
            tool="document",
            input={"path": "doc.md"},
            working_directory=str(tmp_path),
        )
    )

    assert record.status == ToolExecutionStatus.SUCCESS
    assert isinstance(record.output, dict)
    assert record.output["text"] == "# Title"


@pytest.mark.asyncio
async def test_notification_tool_returns_request_metadata(tmp_path: Path) -> None:
    executor = executor_for(NotificationTool(), tmp_path)
    record = await executor.execute(
        ToolExecutionRequest(
            tool="notification",
            input={"title": "Done", "message": "Complete"},
            working_directory=str(tmp_path),
        )
    )

    assert record.status == ToolExecutionStatus.SUCCESS
    assert record.metadata["delivered"] is False


class SlowTool(Tool):
    metadata = ToolMetadata(
        name="slow",
        description="Slow test tool",
        parameters={},
        permissions=[
            PermissionRequirement(
                name="slow.run",
                description="Run slow test",
                risk_level=RiskLevel.LOW,
            )
        ],
        category="test",
        version="1.0.0",
    )

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        await asyncio.sleep(1)
        return ToolResult(status=ToolExecutionStatus.SUCCESS)


@pytest.mark.asyncio
async def test_executor_timeout_cancels_slow_tool(tmp_path: Path) -> None:
    executor = executor_for(SlowTool(), tmp_path)

    record = await executor.execute(
        ToolExecutionRequest(tool="slow", timeout_seconds=0.01, working_directory=str(tmp_path))
    )

    assert record.status == ToolExecutionStatus.TIMEOUT
