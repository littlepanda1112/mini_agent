"""Model adapters."""

from minimal_agent.llm.base import LLM
from minimal_agent.llm.scripted import ScriptedLLM

__all__ = ["LLM", "ScriptedLLM"]
