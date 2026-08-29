"""Trace output interface used by the runtime."""

from typing import Protocol

from minimal_agent.models import TraceEvent


class TraceSink(Protocol):
    def record(self, event: TraceEvent) -> None:
        ...
