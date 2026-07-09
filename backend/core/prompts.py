from pathlib import Path

from backend.core.config import PROMPTS_DIR
from backend.core.exceptions import ConfigurationError
from backend.core.interfaces import PromptBundle
from backend.utils.logging import get_logger


class PromptManager:
    def __init__(self, prompts_dir: Path = PROMPTS_DIR) -> None:
        self._prompts_dir = prompts_dir
        self._logger = get_logger(__name__)

    def load_prompt(self, name: str) -> str:
        path = self._prompts_dir / f"{name}.md"
        if not path.exists():
            raise ConfigurationError(f"Missing prompt file: {path}")
        prompt = path.read_text(encoding="utf-8").strip()
        self._logger.info("prompt_loaded", extra={"prompt": name, "characters": len(prompt)})
        return prompt

    def load_all(self) -> PromptBundle:
        return PromptBundle(
            system=self.load_prompt("system"),
            developer=self.load_prompt("developer"),
            chat=self.load_prompt("chat"),
            summarizer=self.load_prompt("summarizer"),
        )
