"""The hand-written Agent loop will live in this module."""

from __future__ import annotations

from minimal_agent.llm.base import LLM
from minimal_agent.models import RunResult
from minimal_agent.storage.base import SessionStore
from minimal_agent.tools.registry import ToolRegistry
from minimal_agent.tracing.base import TraceSink


class AgentRuntime:
    """Small external interface for the complete Agent runtime."""

    def __init__(
        self,
        *,
        llm: LLM,
        tools: ToolRegistry,
        sessions: SessionStore,
        trace: TraceSink,
        max_steps: int = 8,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        self.llm = llm
        self.tools = tools
        self.sessions = sessions
        self.trace = trace
        self.max_steps = max_steps

    async def run(
        self,
        *,
        user_id: str,
        session_id: str,
        user_input: str,
    ) -> RunResult:
        """Run one user turn. The loop implementation is the next milestone."""
        raise NotImplementedError("Agent loop has not been implemented yet")
