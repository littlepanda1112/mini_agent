import pytest

from minimal_agent.errors import ProtocolError
from minimal_agent.models import FinalAnswer, ToolCall
from minimal_agent.protocol import parse_model_output


def test_parses_supported_model_decisions() -> None:
    assert parse_model_output({"type": "final", "answer": "完成"}) == FinalAnswer(
        answer="完成"
    )
    assert parse_model_output(
        {
            "type": "tool_call",
            "tool": {"name": "calculator", "arguments": {"expression": "1+1"}},
        }
    ) == ToolCall(name="calculator", arguments={"expression": "1+1"})


@pytest.mark.parametrize(
    "output",
    [
        "not json",
        "```json\n{\"type\":\"final\",\"answer\":\"x\"}\n```",
        [],
        {"type": "unknown"},
        {"type": "final", "answer": "  "},
        {"type": "tool_call", "tool": {"name": "", "arguments": {}}},
        {"type": "tool_call", "tool": {"name": "calculator", "arguments": []}},
    ],
)
def test_rejects_invalid_model_output(output) -> None:
    with pytest.raises(ProtocolError):
        parse_model_output(output)
