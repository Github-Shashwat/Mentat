from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field

from backend.core.config import PROJECT_ROOT, load_runtime_config
from backend.core.events import (
    CONVERSATION_UPDATED,
    SESSION_CREATED,
    SESSION_DELETED,
    Event,
    EventBus,
    event_bus,
)
from backend.core.exceptions import SessionNotFoundError
from backend.core.interfaces import ChatMessage, ConversationSession
from backend.utils.logging import get_logger


class SessionStore(BaseModel):
    active_session_id: str | None = None
    sessions: list[ConversationSession] = Field(default_factory=list)


class SessionManager:
    def __init__(self, store_path: Path | None = None, events: EventBus = event_bus) -> None:
        runtime = load_runtime_config()
        path = Path(store_path or runtime.session_store_path)
        self._store_path = path if path.is_absolute() else PROJECT_ROOT / path
        self._events = events
        self._logger = get_logger(__name__)
        self._store = self._load()

    def _load(self) -> SessionStore:
        if not self._store_path.exists():
            return SessionStore()
        data = self._store_path.read_text(encoding="utf-8")
        return SessionStore.model_validate_json(data)

    def _save(self) -> None:
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        self._store_path.write_text(self._store.model_dump_json(indent=2), encoding="utf-8")

    def list_sessions(self) -> list[ConversationSession]:
        return self._store.sessions

    def active_session_id(self) -> str | None:
        return self._store.active_session_id

    async def create_session(self, title: str | None = None) -> ConversationSession:
        session = ConversationSession(title=title or "New conversation")
        self._store.sessions.insert(0, session)
        self._store.active_session_id = session.id
        self._save()
        self._logger.info("session_created", extra={"session_id": session.id})
        await self._events.publish(Event(name=SESSION_CREATED, payload={"session_id": session.id}))
        return session

    async def delete_session(self, session_id: str) -> None:
        original_count = len(self._store.sessions)
        self._store.sessions = [
            session for session in self._store.sessions if session.id != session_id
        ]
        if len(self._store.sessions) == original_count:
            raise SessionNotFoundError(f"Unknown session: {session_id}")
        if self._store.active_session_id == session_id:
            self._store.active_session_id = (
                self._store.sessions[0].id if self._store.sessions else None
            )
        self._save()
        self._logger.info("session_deleted", extra={"session_id": session_id})
        await self._events.publish(Event(name=SESSION_DELETED, payload={"session_id": session_id}))

    def get_session(self, session_id: str) -> ConversationSession:
        for session in self._store.sessions:
            if session.id == session_id:
                return session
        raise SessionNotFoundError(f"Unknown session: {session_id}")

    async def ensure_session(self, session_id: str | None = None) -> ConversationSession:
        if session_id is not None:
            self._store.active_session_id = session_id
            session = self.get_session(session_id)
            self._save()
            return session
        if self._store.active_session_id is not None:
            return self.get_session(self._store.active_session_id)
        return await self.create_session()

    async def append_message(self, session_id: str, message: ChatMessage) -> ConversationSession:
        session = self.get_session(session_id)
        session.messages.append(message)
        session.updated_at = datetime.now(UTC)
        if session.title == "New conversation" and message.role == "user":
            session.title = message.content.strip()[:48] or session.title
        self._save()
        await self._events.publish(
            Event(
                name=CONVERSATION_UPDATED, payload={"session_id": session.id, "role": message.role}
            )
        )
        return session


class ConversationManager(SessionManager):
    """Conversation-oriented facade over persisted sessions."""
