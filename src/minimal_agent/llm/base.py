"""Model seam used by model-driven workflows."""

from typing import Any, Protocol


class LLM(Protocol):
    def complete(
        self,
        messages: list[dict[str, str]],
        tool_definitions: list[dict[str, Any]],
    ) -> str:
        ...
