"""In-process locking scoped to one user session."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from threading import Lock

from minimal_agent.errors import LockTimeoutError


@dataclass(slots=True)
class _LockEntry:
    lock: Lock = field(default_factory=Lock)
    references: int = 0


class SessionLockManager:
    """Serialize runs for one session without globally serializing all runs."""

    def __init__(self) -> None:
        self._guard = Lock()
        self._entries: dict[tuple[str, str], _LockEntry] = {}

    @contextmanager
    def acquire(
        self,
        user_id: str,
        session_id: str,
        timeout: float | None = None,
    ) -> Iterator[None]:
        key = (user_id, session_id)
        with self._guard:
            entry = self._entries.get(key)
            if entry is None:
                entry = _LockEntry()
                self._entries[key] = entry
            entry.references += 1

        acquired = False
        try:
            if timeout is None:
                acquired = entry.lock.acquire()
            else:
                acquired = entry.lock.acquire(timeout=timeout)
            if not acquired:
                raise LockTimeoutError("timed out waiting for the session lock")
            yield
        finally:
            if acquired:
                entry.lock.release()
            with self._guard:
                entry.references -= 1
                if entry.references == 0 and self._entries.get(key) is entry:
                    del self._entries[key]

    @property
    def active_lock_count(self) -> int:
        with self._guard:
            return len(self._entries)
