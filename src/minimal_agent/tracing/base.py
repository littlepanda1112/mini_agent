"""Execution trace seam."""

from typing import Protocol

from minimal_agent.models import TraceEvent


class TraceSink(Protocol):
    async def emit(self, event: TraceEvent) -> None: ...
