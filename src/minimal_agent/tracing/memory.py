"""In-memory TraceSink for deterministic tests."""

from copy import deepcopy

from minimal_agent.models import TraceEvent


class MemoryTraceSink:
    def __init__(self) -> None:
        self.events: list[TraceEvent] = []

    def record(self, event: TraceEvent) -> None:
        self.events.append(deepcopy(event))

    def for_run(self, run_id: str) -> list[TraceEvent]:
        return deepcopy([event for event in self.events if event.run_id == run_id])
