"""Deterministic model adapter for automated tests."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from typing import Any

from minimal_agent.errors import AgentError


class ScriptedLLM:
    def __init__(self, responses: Iterable[str]) -> None:
        self._responses = deque(responses)
        self.requests: list[dict[str, Any]] = []

    async def complete(
        self,
        *,
        messages: Sequence[dict[str, Any]],
        tools: Sequence[dict[str, Any]],
    ) -> str:
        self.requests.append({"messages": list(messages), "tools": list(tools)})
        if not self._responses:
            raise AgentError("MODEL_UNAVAILABLE", "scripted responses exhausted")
        return self._responses.popleft()
