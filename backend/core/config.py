from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from backend.core.exceptions import ConfigurationError
from backend.core.interfaces import ModelInfo, RuntimeConfig

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "configs"
PROMPTS_DIR = CONFIG_DIR / "prompts"


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigurationError(f"Missing configuration file: {path}")
    with path.open("r", encoding="utf-8") as handle:
        value = yaml.safe_load(handle) or {}
    if not isinstance(value, dict):
        raise ConfigurationError(f"Configuration file must contain a mapping: {path}")
    return value


def load_runtime_config(path: Path | None = None) -> RuntimeConfig:
    raw = _read_yaml(path or CONFIG_DIR / "runtime.yaml")
    return RuntimeConfig.model_validate(raw)


def load_model_config(path: Path | None = None) -> list[ModelInfo]:
    raw = _read_yaml(path or CONFIG_DIR / "models.yaml")
    models = raw.get("models", [])
    if not isinstance(models, list):
        raise ConfigurationError("models.yaml must define a models list")
    return [ModelInfo.model_validate(model) for model in models]
