"""In-memory trace adapter for automated tests."""

from minimal_agent.models import TraceEvent


class MemoryTraceSink:
    def __init__(self) -> None:
        self.events: list[TraceEvent] = []

    async def emit(self, event: TraceEvent) -> None:
        self.events.append(event)
