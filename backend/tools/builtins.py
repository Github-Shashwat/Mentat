from __future__ import annotations

import asyncio
import csv
import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

from backend.tools.base import Tool
from backend.tools.results import ToolResult
from backend.tools.schemas import (
    PermissionRequirement,
    RiskLevel,
    ToolExecutionRequest,
    ToolExecutionStatus,
    ToolMetadata,
)
from backend.tools.tool_context import ToolContext


def permission(
    name: str,
    description: str,
    risk: RiskLevel,
    confirmation: bool = False,
    dangerous: bool = False,
) -> PermissionRequirement:
    return PermissionRequirement(
        name=name,
        description=description,
        risk_level=risk,
        confirmation_required=confirmation,
        dangerous=dangerous,
    )


class FilesystemTool(Tool):
    metadata = ToolMetadata(
        name="filesystem",
        description="Read, write, search, list, copy, move, rename, and delete allowed files.",
        category="system",
        version="1.0.0",
        parameters={"action": "read|write|search|list|copy|move|rename|delete"},
        permissions=[
            permission("filesystem.read", "Read files and list directories", RiskLevel.LOW),
            permission("filesystem.write", "Write or move files", RiskLevel.MEDIUM),
            permission(
                "filesystem.delete",
                "Delete files or directories",
                RiskLevel.HIGH,
                confirmation=True,
                dangerous=True,
            ),
        ],
        examples=[{"action": "read", "path": "README.md"}],
    )

    def required_permissions(self, request: ToolExecutionRequest) -> list[PermissionRequirement]:
        action = request.input.get("action")
        if action in {"delete"}:
            return [self.metadata.permissions[2]]
        if action in {"write", "copy", "move", "rename"}:
            return [self.metadata.permissions[1]]
        return [self.metadata.permissions[0]]

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        action = str(request.input.get("action", "list"))
        if action == "list":
            directory = context.resolve_path(str(request.input.get("directory", ".")))
            return ToolResult(
                status=ToolExecutionStatus.SUCCESS,
                output=[item.name for item in directory.iterdir()],
                metadata={"directory": str(directory)},
            )
        if action == "read":
            path = context.resolve_path(str(request.input["path"]))
            return ToolResult(
                status=ToolExecutionStatus.SUCCESS,
                output=path.read_text(encoding="utf-8", errors="replace"),
                metadata={"path": str(path), "suffix": path.suffix},
            )
        if action == "write":
            path = context.resolve_path(str(request.input["path"]))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(request.input.get("content", "")), encoding="utf-8")
            return ToolResult(status=ToolExecutionStatus.SUCCESS, output={"written": str(path)})
        if action == "search":
            directory = context.resolve_path(str(request.input.get("directory", ".")))
            pattern = str(request.input.get("query", ""))
            matches = [
                str(path)
                for path in directory.rglob("*")
                if path.is_file() and pattern.lower() in path.name.lower()
            ]
            return ToolResult(status=ToolExecutionStatus.SUCCESS, output=matches)
        if action in {"copy", "move", "rename"}:
            source = context.resolve_path(str(request.input["source"]))
            destination = context.resolve_path(str(request.input["destination"]))
            destination.parent.mkdir(parents=True, exist_ok=True)
            if action == "copy":
                shutil.copy2(source, destination)
            else:
                shutil.move(str(source), str(destination))
            return ToolResult(
                status=ToolExecutionStatus.SUCCESS, output={"destination": str(destination)}
            )
        if action == "delete":
            target = context.resolve_path(str(request.input["target"]))
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
            return ToolResult(status=ToolExecutionStatus.SUCCESS, output={"deleted": str(target)})
        return ToolResult(
            status=ToolExecutionStatus.ERROR, errors=[f"Unknown filesystem action: {action}"]
        )


class GitTool(Tool):
    metadata = ToolMetadata(
        name="git",
        description="Run safe git operations in an allowed repository.",
        category="development",
        version="1.0.0",
        parameters={"action": "clone|status|commit|diff|branch|log|checkout|pull|push"},
        permissions=[
            permission("git.read", "Inspect repository state", RiskLevel.LOW),
            permission("git.write", "Change local repository state", RiskLevel.MEDIUM),
            permission(
                "git.push",
                "Push commits to a remote",
                RiskLevel.HIGH,
                confirmation=True,
                dangerous=True,
            ),
        ],
        examples=[{"action": "status", "directory": "."}],
    )

    def required_permissions(self, request: ToolExecutionRequest) -> list[PermissionRequirement]:
        action = request.input.get("action")
        if action == "push":
            return [self.metadata.permissions[2]]
        if action in {"clone", "commit", "checkout", "pull"}:
            return [self.metadata.permissions[1]]
        return [self.metadata.permissions[0]]

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        action = str(request.input.get("action", "status"))
        directory = context.resolve_path(str(request.input.get("directory", ".")))
        commands = {
            "status": ["git", "status", "--short"],
            "diff": ["git", "diff"],
            "branch": ["git", "branch", "--all"],
            "log": ["git", "log", "--oneline", "-n", str(request.input.get("limit", 20))],
            "pull": ["git", "pull"],
            "push": ["git", "push"],
        }
        command: list[str] | None
        if action == "clone":
            command = [
                "git",
                "clone",
                str(request.input["repository"]),
                str(request.input["destination"]),
            ]
        elif action == "commit":
            command = ["git", "commit", "-m", str(request.input["message"])]
        elif action == "checkout":
            command = ["git", "checkout", str(request.input["ref"])]
        else:
            command = commands.get(action)
        if command is None:
            return ToolResult(
                status=ToolExecutionStatus.ERROR, errors=[f"Unknown git action: {action}"]
            )
        return await run_process(command, directory, request.timeout_seconds or 60)


class TerminalTool(Tool):
    metadata = ToolMetadata(
        name="terminal",
        description=(
            "Execute approved shell commands with timeout, cwd, stdout, stderr, "
            "and exit code capture."
        ),
        category="system",
        version="1.0.0",
        parameters={"command": "Command string", "working_directory": "Optional cwd"},
        permissions=[
            permission(
                "terminal.execute",
                "Execute shell commands",
                RiskLevel.HIGH,
                confirmation=True,
                dangerous=True,
            )
        ],
        examples=[{"command": "python --version"}],
    )

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        command = str(request.input["command"])
        directory = context.resolve_path(
            request.working_directory or request.input.get("working_directory", ".")
        )
        shell = sys.platform == "win32"
        args = command if shell else ["/bin/sh", "-lc", command]
        return await run_process(args, directory, request.timeout_seconds or 30, shell=shell)


class PythonTool(Tool):
    metadata = ToolMetadata(
        name="python",
        description=(
            "Execute approved Python scripts in a temporary file and capture output "
            "or exceptions."
        ),
        category="development",
        version="1.0.0",
        parameters={"code": "Python source code"},
        permissions=[
            permission(
                "python.execute",
                "Execute Python code",
                RiskLevel.HIGH,
                confirmation=True,
                dangerous=True,
            )
        ],
        examples=[{"code": "print('hello')"}],
    )

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        code = str(request.input["code"])
        with tempfile.NamedTemporaryFile(
            "w", suffix=".py", delete=False, encoding="utf-8"
        ) as handle:
            handle.write(code)
            script = Path(handle.name)
        try:
            return await run_process(
                [sys.executable, str(script)],
                context.working_directory,
                request.timeout_seconds or 30,
            )
        finally:
            script.unlink(missing_ok=True)


class BrowserTool(Tool):
    metadata = ToolMetadata(
        name="browser",
        description=(
            "Use Playwright for headless URL opening, text extraction, screenshots, "
            "forms, clicks, and search."
        ),
        category="web",
        version="1.0.0",
        parameters={"action": "open|extract_text|screenshot|fill|click|download|google_search"},
        permissions=[
            permission(
                "browser.navigate", "Navigate web pages", RiskLevel.MEDIUM, confirmation=True
            ),
            permission(
                "browser.download",
                "Download files",
                RiskLevel.HIGH,
                confirmation=True,
                dangerous=True,
            ),
        ],
        examples=[{"action": "extract_text", "url": "https://example.com"}],
    )

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return ToolResult(
                status=ToolExecutionStatus.ERROR,
                errors=["Playwright is not installed. Install it before using browser tools."],
            )

        action = str(request.input.get("action", "open"))
        url = str(request.input.get("url", ""))
        if action == "google_search":
            url = f"https://www.google.com/search?q={request.input.get('query', '')}"
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                headless=bool(request.input.get("headless", True))
            )
            page = await browser.new_page()
            await page.goto(url)
            output: Any = {"url": page.url}
            if action in {"extract_text", "google_search"}:
                output = await page.locator("body").inner_text()
            elif action == "screenshot":
                path = context.resolve_path(
                    str(request.input.get("path", "data/screenshots/page.png"))
                )
                path.parent.mkdir(parents=True, exist_ok=True)
                await page.screenshot(path=str(path), full_page=True)
                output = {"screenshot": str(path)}
            elif action == "fill":
                await page.fill(str(request.input["selector"]), str(request.input["value"]))
            elif action == "click":
                await page.click(str(request.input["selector"]))
            await browser.close()
            return ToolResult(status=ToolExecutionStatus.SUCCESS, output=output)


class DocumentTool(Tool):
    metadata = ToolMetadata(
        name="document",
        description="Read and extract text, metadata, tables, and image references from documents.",
        category="documents",
        version="1.0.0",
        parameters={"path": "PDF, DOCX, Markdown, TXT, CSV, or JSON file path"},
        permissions=[permission("document.read", "Read documents", RiskLevel.LOW)],
        examples=[{"path": "docs/architecture.md"}],
    )

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        path = context.resolve_path(str(request.input["path"]))
        suffix = path.suffix.lower()
        text = ""
        metadata: dict[str, Any] = {"path": str(path), "suffix": suffix}
        if suffix in {".txt", ".md", ".py"}:
            text = path.read_text(encoding="utf-8", errors="replace")
        elif suffix == ".json":
            value = json.loads(path.read_text(encoding="utf-8"))
            text = json.dumps(value, indent=2)
        elif suffix == ".csv":
            with path.open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.reader(handle))
            text = "\n".join(",".join(row) for row in rows)
            metadata["rows"] = len(rows)
        elif suffix == ".pdf":
            text, metadata = read_pdf(path, metadata)
        elif suffix == ".docx":
            text, metadata = read_docx(path, metadata)
        else:
            return ToolResult(
                status=ToolExecutionStatus.ERROR, errors=[f"Unsupported document type: {suffix}"]
            )
        return ToolResult(
            status=ToolExecutionStatus.SUCCESS, output={"text": text}, metadata=metadata
        )


class NotificationTool(Tool):
    metadata = ToolMetadata(
        name="notification",
        description="Create desktop notification requests.",
        category="system",
        version="1.0.0",
        parameters={"title": "Notification title", "message": "Notification message"},
        permissions=[permission("notification.send", "Send desktop notifications", RiskLevel.LOW)],
        examples=[{"title": "Sentinel AI", "message": "Task complete"}],
    )

    async def execute(self, context: ToolContext, request: ToolExecutionRequest) -> ToolResult:
        return ToolResult(
            status=ToolExecutionStatus.SUCCESS,
            output={"title": request.input.get("title"), "message": request.input.get("message")},
            metadata={
                "delivered": False,
                "reason": "Desktop notification bridge is not attached yet.",
            },
        )


async def run_process(
    command: str | list[str],
    cwd: Path,
    timeout_seconds: float,
    shell: bool = False,
) -> ToolResult:
    try:
        if shell:
            command_text = command if isinstance(command, str) else " ".join(command)
            process = await asyncio.create_subprocess_shell(
                command_text,
                cwd=str(cwd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        else:
            command_args = command if isinstance(command, list) else [command]
            process = await asyncio.create_subprocess_exec(
                *command_args,
                cwd=str(cwd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout_seconds)
        status = (
            ToolExecutionStatus.SUCCESS if process.returncode == 0 else ToolExecutionStatus.ERROR
        )
        return ToolResult(
            status=status,
            output={
                "stdout": stdout.decode(errors="replace"),
                "stderr": stderr.decode(errors="replace"),
                "exit_code": process.returncode,
            },
        )
    except TimeoutError:
        return ToolResult(status=ToolExecutionStatus.TIMEOUT, errors=["Command timed out"])
    except Exception as exc:
        return ToolResult(
            status=ToolExecutionStatus.ERROR,
            errors=[str(exc), traceback.format_exc()],
        )


def read_pdf(path: Path, metadata: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "", metadata | {"error": "pypdf is not installed"}
    reader = PdfReader(str(path))
    metadata["pages"] = len(reader.pages)
    metadata["document_metadata"] = dict(reader.metadata or {})
    return "\n".join(page.extract_text() or "" for page in reader.pages), metadata


def read_docx(path: Path, metadata: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    try:
        from docx import Document
    except ImportError:
        return "", metadata | {"error": "python-docx is not installed"}
    document = Document(str(path))
    metadata["paragraphs"] = len(document.paragraphs)
    metadata["tables"] = len(document.tables)
    return "\n".join(paragraph.text for paragraph in document.paragraphs), metadata


def builtin_tools() -> list[Tool]:
    return [
        FilesystemTool(),
        GitTool(),
        TerminalTool(),
        PythonTool(),
        BrowserTool(),
        DocumentTool(),
        NotificationTool(),
    ]
