"""Deterministic LLM adapter for offline tests."""

from collections.abc import Iterable
from copy import deepcopy
import json
from typing import Any

from minimal_agent.errors import ModelError


class ScriptedLLM:
    def __init__(self, outputs: Iterable[str | dict[str, Any]]) -> None:
        self._outputs = iter(outputs)
        self.calls: list[dict[str, Any]] = []

    def complete(
        self,
        messages: list[dict[str, str]],
        tool_definitions: list[dict[str, Any]],
    ) -> str:
        self.calls.append(
            {
                "messages": deepcopy(messages),
                "tool_definitions": deepcopy(tool_definitions),
            }
        )
        try:
            output = next(self._outputs)
        except StopIteration as error:
            raise ModelError("scripted model has no remaining output") from error
        if isinstance(output, str):
            return output
        return json.dumps(output, ensure_ascii=False)
