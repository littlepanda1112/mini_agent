"""Session persistence interface used by the runtime."""

from typing import Protocol

from minimal_agent.models import Session, TodoItem


class SessionStore(Protocol):
    def load_or_create(self, user_id: str, session_id: str) -> Session:
        ...

    def save(self, session: Session) -> None:
        ...


class TodoStore(Protocol):
    def add(
        self,
        user_id: str,
        session_id: str,
        content: str,
        idempotency_key: str,
    ) -> TodoItem:
        ...

    def list(self, user_id: str, session_id: str) -> list[TodoItem]:
        ...

    def complete(
        self,
        user_id: str,
        session_id: str,
        todo_id: str,
    ) -> TodoItem:
        ...
