class AICoreError(Exception):
    """Base exception for AI Core failures."""


class ConfigurationError(AICoreError):
    """Raised when runtime, model, or prompt configuration is invalid."""


class ModelNotFoundError(AICoreError):
    """Raised when a configured model cannot be found."""


class ProviderUnavailableError(AICoreError):
    """Raised when an LLM provider cannot be reached."""


class GenerationCancelledError(AICoreError):
    """Raised when a generation stream is cancelled."""


class SessionNotFoundError(AICoreError):
    """Raised when a conversation session cannot be found."""
