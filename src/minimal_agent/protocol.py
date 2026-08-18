"""Strict JSON protocol between the runtime and the model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from minimal_agent.models import ToolCall


@dataclass(frozen=True)
class FinalDecision:
    reasoning_summary: str
    answer: str


@dataclass(frozen=True)
class ToolDecision:
    reasoning_summary: str
    tool: ToolCall


ModelDecision: TypeAlias = FinalDecision | ToolDecision


def parse_model_output(raw_output: str) -> ModelDecision:
    """Parse and validate one model response."""
    raise NotImplementedError("Model output parsing has not been implemented yet")
