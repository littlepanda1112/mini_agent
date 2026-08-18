"""Context selection and basic history compression."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from minimal_agent.models import Message, Session


class ContextManager:
    """Build model input from a session summary and recent messages."""

    def __init__(self, *, recent_message_limit: int = 8) -> None:
        self.recent_message_limit = recent_message_limit

    def build(
        self,
        *,
        session: Session,
        messages: Sequence[Message],
        tool_definitions: Sequence[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Context construction will be implemented with the Agent loop."""
        raise NotImplementedError("Context management has not been implemented yet")
