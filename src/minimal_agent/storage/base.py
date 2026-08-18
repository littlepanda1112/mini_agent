"""Persistence seam for sessions and messages."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from minimal_agent.models import Message, Session, SessionKey


class SessionStore(Protocol):
    async def load(self, key: SessionKey) -> Session | None: ...

    async def save(self, session: Session) -> None: ...

    async def append_message(self, message: Message) -> None: ...

    async def list_messages(self, key: SessionKey) -> Sequence[Message]: ...
