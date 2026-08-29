"""Session persistence interface used by the runtime."""

from typing import Protocol

from minimal_agent.models import Session


class SessionStore(Protocol):
    def load_or_create(self, user_id: str, session_id: str) -> Session:
        ...

    def save(self, session: Session) -> None:
        ...
