from __future__ import annotations

import asyncio
import time
from datetime import datetime
from pathlib import Path

from backend.core.config import PROJECT_ROOT
from backend.tools.logging import tool_logger
from backend.tools.permissions import PermissionEngine
from backend.tools.registry import ToolRegistry
from backend.tools.schemas import (
    ToolExecutionRecord,
    ToolExecutionRequest,
    ToolExecutionStatus,
    utc_now,
)
from backend.tools.tool_context import ToolContext


class ToolExecutor:
    def __init__(
        self,
        registry: ToolRegistry,
        permission_engine: PermissionEngine | None = None,
    ) -> None:
        self._registry = registry
        self._permissions = permission_engine or PermissionEngine()
        self._history: list[ToolExecutionRecord] = []
        self._active: dict[str, asyncio.Task[ToolExecutionRecord]] = {}

    def history(self) -> list[ToolExecutionRecord]:
        return list(reversed(self._history))

    async def execute(self, request: ToolExecutionRequest) -> ToolExecutionRecord:
        started_at = utc_now()
        started = time.perf_counter()
        tool = self._registry.get(request.tool)
        if tool is None:
            return self._record(
                request=request,
                started_at=started_at,
                started=started,
                status=ToolExecutionStatus.ERROR,
                errors=[f"Unknown tool: {request.tool}"],
            )

        context = ToolContext(
            execution_id="pending",
            working_directory=Path(request.working_directory or PROJECT_ROOT).resolve(),
            allowed_paths=self._permissions.allowed_paths,
        )
        decision = self._permissions.evaluate(request, tool.required_permissions(request), context)
        if not decision.allowed:
            tool_logger.warning(
                "tool_permission_denied",
                extra={"tool": request.tool, "reasons": decision.reasons},
            )
            return self._record(
                request=request,
                started_at=started_at,
                started=started,
                status=ToolExecutionStatus.DENIED,
                errors=decision.reasons,
                metadata={"required_approval": decision.required_approval},
            )

        try:
            result = await asyncio.wait_for(
                tool.execute(context, request),
                timeout=request.timeout_seconds,
            )
            record = self._record(
                request=request,
                started_at=started_at,
                started=started,
                status=result.status,
                output=result.output,
                errors=result.errors,
                metadata=result.metadata | {"approval_used": request.approved},
            )
            tool_logger.info(
                "tool_executed",
                extra={
                    "tool": request.tool,
                    "status": record.status,
                    "duration_ms": round(record.duration_ms, 2),
                },
            )
            return record
        except TimeoutError:
            return self._record(
                request=request,
                started_at=started_at,
                started=started,
                status=ToolExecutionStatus.TIMEOUT,
                errors=["Tool execution timed out"],
            )
        except asyncio.CancelledError:
            return self._record(
                request=request,
                started_at=started_at,
                started=started,
                status=ToolExecutionStatus.CANCELLED,
                errors=["Tool execution cancelled"],
            )
        except Exception as exc:
            tool_logger.error(
                "tool_execution_failed", extra={"tool": request.tool, "error": str(exc)}
            )
            return self._record(
                request=request,
                started_at=started_at,
                started=started,
                status=ToolExecutionStatus.ERROR,
                errors=[str(exc)],
            )

    def _record(
        self,
        request: ToolExecutionRequest,
        started_at: datetime,
        started: float,
        status: ToolExecutionStatus,
        output: object | None = None,
        errors: list[str] | None = None,
        metadata: dict[str, object] | None = None,
    ) -> ToolExecutionRecord:
        finished_at = utc_now()
        record = ToolExecutionRecord(
            tool=request.tool,
            status=status,
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=(time.perf_counter() - started) * 1000,
            input=request.input,
            output=output,
            errors=errors or [],
            metadata=metadata or {},
        )
        self._history.append(record)
        return record
