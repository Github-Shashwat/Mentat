from functools import lru_cache

from backend.core.config import load_runtime_config
from backend.core.context import ContextBuilder
from backend.core.interfaces import LLMProvider
from backend.core.prompts import PromptManager
from backend.core.registry import ModelRegistry, ToolRegistry
from backend.core.session import SessionManager
from backend.core.streaming import StreamingManager
from backend.llm.manager import LLMManager
from backend.llm.providers import OllamaProvider
from backend.memory.manager import MemoryManager
from backend.tasks.manager import TaskManager
from backend.tools.manager import ToolManager
from backend.workflows.executor import WorkflowEngine


@lru_cache
def get_prompt_manager() -> PromptManager:
    return PromptManager()


@lru_cache
def get_model_registry() -> ModelRegistry:
    return ModelRegistry()


@lru_cache
def get_tool_registry() -> ToolRegistry:
    return ToolRegistry()


@lru_cache
def get_session_manager() -> SessionManager:
    return SessionManager()


@lru_cache
def get_streaming_manager() -> StreamingManager:
    return StreamingManager()


@lru_cache
def get_tool_manager() -> ToolManager:
    return ToolManager()


@lru_cache
def get_memory_manager() -> MemoryManager:
    return MemoryManager()


@lru_cache
def get_task_manager() -> TaskManager:
    return TaskManager(WorkflowEngine.create(get_tool_manager(), memory=get_memory_manager()))


@lru_cache
def get_llm_manager() -> LLMManager:
    runtime = load_runtime_config()
    providers: dict[str, LLMProvider] = {
        "ollama": OllamaProvider(
            base_url=runtime.ollama_base_url,
            timeout_seconds=runtime.request_timeout_seconds,
        )
    }
    return LLMManager(
        providers=providers,
        model_registry=get_model_registry(),
        session_manager=get_session_manager(),
        context_builder=ContextBuilder(get_prompt_manager()),
        streaming_manager=get_streaming_manager(),
    )
