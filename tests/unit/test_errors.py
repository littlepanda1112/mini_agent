import pytest

from minimal_agent.errors import (
    AgentError,
    MaxStepsExceeded,
    ModelError,
    ProtocolError,
    StorageError,
    ToolError,
    ToolRegistrationError,
)


@pytest.mark.parametrize(
    "error_type",
    [
        ModelError,
        ProtocolError,
        ToolError,
        ToolRegistrationError,
        StorageError,
        MaxStepsExceeded,
    ],
)
def test_controlled_errors_inherit_agent_error(error_type: type[AgentError]) -> None:
    assert issubclass(error_type, AgentError)


def test_tool_registration_error_is_also_a_value_error() -> None:
    assert issubclass(ToolRegistrationError, ValueError)
