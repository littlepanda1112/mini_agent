import json

import pytest

from minimal_agent.errors import ModelError
from minimal_agent.llm import ScriptedLLM


def test_returns_scripted_outputs_in_order_and_records_copies() -> None:
    llm = ScriptedLLM([{"type": "final", "answer": "一"}, "second"])
    messages = [{"role": "user", "content": "question"}]
    schemas = [{"name": "calculator"}]

    first = llm.complete(messages, schemas)
    messages[0]["content"] = "changed"
    schemas[0]["name"] = "changed"

    assert json.loads(first) == {"type": "final", "answer": "一"}
    assert llm.complete([], []) == "second"
    assert llm.calls[0] == {
        "messages": [{"role": "user", "content": "question"}],
        "tool_definitions": [{"name": "calculator"}],
    }
    llm.calls[0]["messages"][0]["content"] = "record changed"
    assert messages[0]["content"] == "changed"


def test_raises_model_error_when_outputs_are_exhausted() -> None:
    llm = ScriptedLLM([])

    with pytest.raises(ModelError, match="no remaining output"):
        llm.complete([], [])
