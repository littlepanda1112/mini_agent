"""Execution trace adapters."""

from minimal_agent.tracing.base import TraceSink
from minimal_agent.tracing.memory import MemoryTraceSink

__all__ = ["MemoryTraceSink", "TraceSink"]
