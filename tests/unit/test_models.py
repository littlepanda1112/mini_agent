from typing import get_args

import pytest

from minimal_agent.models import (
    FinalAnswer,
    Message,
    ModelDecision,
    Session,
    ToolCall,
    ToolResult,
    TraceEvent,
)


def test_sessions_are_identified_by_user_and_session() -> None:
    first = Session(user_id="user-a", session_id="window-1")
    second = Session(user_id="user-a", session_id="window-2")

    assert (first.user_id, first.session_id) != (second.user_id, second.session_id)


def test_session_defaults_are_independent() -> None:
    first = Session(user_id="user-a", session_id="window-1")
    second = Session(user_id="user-a", session_id="window-2")

    first.messages.append(Message(role="user", content="hello"))

    assert second.messages == []
    assert first.summary == ""
    assert first.version == 0


def test_message_content_must_be_a_string() -> None:
    with pytest.raises(TypeError, match="content must be a string"):
        Message(role="tool", content={"result": 7})  # type: ignore[arg-type]


def test_model_decision_contains_only_supported_decisions() -> None:
    assert set(get_args(ModelDecision)) == {ToolCall, FinalAnswer}


def test_tool_result_represents_success_and_failure() -> None:
    success = ToolResult(name="calculator", ok=True, data=7)
    failure = ToolResult(name="calculator", ok=False, error="division by zero")

    assert success.data == 7
    assert success.error is None
    assert failure.data is None
    assert failure.error == "division by zero"


def test_failed_tool_result_requires_an_error() -> None:
    with pytest.raises(ValueError, match="requires an error"):
        ToolResult(name="calculator", ok=False)


def test_trace_event_payload_defaults_are_independent() -> None:
    first = TraceEvent(run_id="run-1", event="started")
    second = TraceEvent(run_id="run-2", event="started")

    first.payload["step"] = 1

    assert second.payload == {}
