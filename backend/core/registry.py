from __future__ import annotations

from dataclasses import dataclass

from backend.core.config import load_model_config, load_runtime_config
from backend.core.exceptions import ModelNotFoundError
from backend.core.interfaces import ModelInfo, ToolDefinition
from backend.utils.logging import get_logger


class ModelRegistry:
    def __init__(
        self, models: list[ModelInfo] | None = None, default_model_id: str | None = None
    ) -> None:
        runtime = load_runtime_config()
        self._models = {model.id: model for model in (models or load_model_config())}
        self._selected_model_id = default_model_id or runtime.default_model
        self._logger = get_logger(__name__)
        self.get(self._selected_model_id)

    def list_models(self) -> list[ModelInfo]:
        return list(self._models.values())

    def get(self, model_id: str) -> ModelInfo:
        model = self._models.get(model_id)
        if model is None:
            raise ModelNotFoundError(f"Unknown model: {model_id}")
        return model

    def selected(self) -> ModelInfo:
        return self.get(self._selected_model_id)

    async def select(self, model_id: str) -> ModelInfo:
        model = self.get(model_id)
        self._selected_model_id = model.id
        self._logger.info(
            "model_selected", extra={"model_id": model.id, "provider": model.provider}
        )
        return model


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.name] = tool

    def list_tools(self, enabled_only: bool = False) -> list[ToolDefinition]:
        tools = list(self._tools.values())
        if enabled_only:
            return [tool for tool in tools if tool.enabled]
        return tools

    def get(self, name: str) -> ToolDefinition | None:
        return self._tools.get(name)


@dataclass(frozen=True)
class CoreRegistries:
    models: ModelRegistry
    tools: ToolRegistry
