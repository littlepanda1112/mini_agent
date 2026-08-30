"""In-memory SessionStore for deterministic single-threaded tests."""

from copy import deepcopy

from minimal_agent.models import Session

# 字典实现memory，但数据不会持久化
class MemorySessionStore:
    def __init__(self) -> None:
        self._sessions: dict[tuple[str, str], Session] = {}

    def load_or_create(self, user_id: str, session_id: str) -> Session:
        key = (user_id, session_id)
        session = self._sessions.get(key)
        if session is None:
            session = Session(user_id=user_id, session_id=session_id)
            self._sessions[key] = session
        return deepcopy(session)

    def save(self, session: Session) -> None:
        key = (session.user_id, session.session_id)
        self._sessions[key] = deepcopy(session)
