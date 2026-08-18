"""Seam between the runtime and a model provider."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol


class LLM(Protocol):
    async def complete(
        self,
        *,
        messages: Sequence[dict[str, Any]],
        tools: Sequence[dict[str, Any]],
    ) -> str: ...
