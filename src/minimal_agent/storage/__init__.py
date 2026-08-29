"""Session storage interface and in-memory adapter."""

from minimal_agent.storage.base import SessionStore
from minimal_agent.storage.memory import MemorySessionStore

__all__ = ["MemorySessionStore", "SessionStore"]
