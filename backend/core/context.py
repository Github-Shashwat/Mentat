from backend.core.interfaces import ChatMessage, ConversationSession
from backend.core.prompts import PromptManager


class ContextBuilder:
    """Builds provider-ready chat context from prompts, history, and user input."""

    def __init__(self, prompt_manager: PromptManager) -> None:
        self._prompt_manager = prompt_manager

    def build(self, session: ConversationSession, current_user_message: str) -> list[ChatMessage]:
        """Return ordered messages for the active chat turn."""

        prompts = self._prompt_manager.load_all()
        messages = [
            ChatMessage(role="system", content=prompts.system),
            ChatMessage(role="developer", content=prompts.developer),
        ]
        messages.extend(session.messages)
        messages.append(ChatMessage(role="user", content=current_user_message))
        return messages
