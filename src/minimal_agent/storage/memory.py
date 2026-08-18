"""In-memory persistence adapter for runtime tests."""

from __future__ import annotations

from minimal_agent.models import Message, Session, SessionKey


class MemorySessionStore:
    def __init__(self) -> None:
        self._sessions: dict[SessionKey, Session] = {}
        self._messages: dict[SessionKey, list[Message]] = {}

    async def load(self, key: SessionKey) -> Session | None:
        return self._sessions.get(key)

    async def save(self, session: Session) -> None:
        self._sessions[session.key] = session

    async def append_message(self, message: Message) -> None:
        self._messages.setdefault(message.key, []).append(message)

    async def list_messages(self, key: SessionKey) -> list[Message]:
        return list(self._messages.get(key, []))
