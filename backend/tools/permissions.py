from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from backend.core.config import PROJECT_ROOT
from backend.tools.schemas import PermissionRequirement, RiskLevel, ToolExecutionRequest
from backend.tools.tool_context import ToolContext


class PermissionDecision(BaseModel):
    allowed: bool
    reasons: list[str] = Field(default_factory=list)
    required_approval: bool = False


class PermissionEngine:
    def __init__(self, allowed_paths: list[Path] | None = None) -> None:
        self._allowed_paths = [path.resolve() for path in (allowed_paths or [PROJECT_ROOT])]

    @property
    def allowed_paths(self) -> list[Path]:
        return self._allowed_paths

    def evaluate(
        self,
        request: ToolExecutionRequest,
        permissions: list[PermissionRequirement],
        context: ToolContext,
    ) -> PermissionDecision:
        reasons: list[str] = []
        requires_approval = any(
            permission.confirmation_required or permission.risk_level == RiskLevel.HIGH
            for permission in permissions
        )
        if requires_approval and not request.approved:
            reasons.append("User approval is required for this operation.")

        if not self.is_path_allowed(context.working_directory):
            reasons.append(
                f"Working directory is outside allowed roots: {context.working_directory}"
            )

        for key in ["path", "source", "destination", "directory", "target"]:
            raw_value = request.input.get(key)
            if isinstance(raw_value, str):
                path = context.resolve_path(raw_value)
                if not self.is_path_allowed(path):
                    reasons.append(f"Path is outside allowed roots: {path}")

        return PermissionDecision(
            allowed=not reasons,
            reasons=reasons,
            required_approval=requires_approval,
        )

    def is_path_allowed(self, path: Path) -> bool:
        resolved = path.resolve()
        return any(resolved == root or root in resolved.parents for root in self._allowed_paths)
