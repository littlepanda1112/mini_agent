import json

import pytest

from minimal_agent.errors import ToolError, ToolRegistrationError
from minimal_agent.models import ToolResult
from minimal_agent.tools import ToolContext, ToolDefinition, ToolRegistry


@pytest.fixture
def context() -> ToolContext:
    return ToolContext(
        user_id="user-a",
        session_id="window-1",
        run_id="run-1",
        step=1,
    )


def value_tool(handler=None) -> ToolDefinition:
    return ToolDefinition(
        name="value",
        description="Return an integer value.",
        input_schema={
            "type": "object",
            "properties": {"value": {"type": "integer"}},
            "required": ["value"],
            "additionalProperties": False,
        },
        handler=handler
        or (
            lambda arguments, _context: ToolResult(
                name="value", ok=True, data=arguments["value"]
            )
        ),
    )


def test_registers_and_executes_a_valid_tool(context: ToolContext) -> None:
    received: list[tuple[dict[str, int], ToolContext]] = []

    def handler(arguments, tool_context):
        received.append((arguments, tool_context))
        return ToolResult(name="value", ok=True, data=arguments["value"])

    registry = ToolRegistry()
    registry.register(value_tool(handler))

    result = registry.execute("value", {"value": 7}, context)

    assert result == ToolResult(name="value", ok=True, data=7)
    assert received == [({"value": 7}, context)]


def test_rejects_duplicate_names() -> None:
    registry = ToolRegistry()
    registry.register(value_tool())

    with pytest.raises(ToolRegistrationError, match="already registered"):
        registry.register(value_tool())


@pytest.mark.parametrize(
    ("name", "description", "message"),
    [
        ("  ", "description", "name must not be empty"),
        ("value", "  ", "description must not be empty"),
    ],
)
def test_rejects_empty_definition_fields(name, description, message) -> None:
    definition = value_tool()
    invalid = ToolDefinition(
        name=name,
        description=description,
        input_schema=definition.input_schema,
        handler=definition.handler,
    )

    with pytest.raises(ToolRegistrationError, match=message):
        ToolRegistry().register(invalid)


def test_rejects_an_invalid_json_schema() -> None:
    definition = value_tool()
    invalid = ToolDefinition(
        name=definition.name,
        description=definition.description,
        input_schema={"type": "not-a-json-schema-type"},
        handler=definition.handler,
    )

    with pytest.raises(ToolRegistrationError, match="input_schema is invalid"):
        ToolRegistry().register(invalid)


def test_unknown_tool_fails(context: ToolContext) -> None:
    with pytest.raises(ToolError, match="unknown tool: missing"):
        ToolRegistry().execute("missing", {}, context)


@pytest.mark.parametrize(
    ("arguments", "field"),
    [
        ({}, "value"),
        ({"value": "7"}, "value"),
        ({"value": 7, "extra": True}, "extra"),
    ],
)
def test_schema_validation_rejects_invalid_arguments(
    arguments, field, context: ToolContext
) -> None:
    registry = ToolRegistry()
    registry.register(value_tool())

    with pytest.raises(ToolError, match=field):
        registry.execute("value", arguments, context)


def test_handler_exception_is_converted_and_chained(context: ToolContext) -> None:
    def broken_handler(_arguments, _context):
        raise RuntimeError("boom")

    registry = ToolRegistry()
    registry.register(value_tool(broken_handler))

    with pytest.raises(ToolError, match="tool value failed: boom") as caught:
        registry.execute("value", {"value": 7}, context)

    assert isinstance(caught.value.__cause__, RuntimeError)


def test_schemas_do_not_expose_handlers() -> None:
    registry = ToolRegistry()
    registry.register(value_tool())

    schemas = registry.schemas()

    assert schemas == [
        {
            "name": "value",
            "description": "Return an integer value.",
            "input_schema": {
                "type": "object",
                "properties": {"value": {"type": "integer"}},
                "required": ["value"],
                "additionalProperties": False,
            },
        }
    ]
    assert "handler" not in json.dumps(schemas)


def test_schema_exports_cannot_mutate_registered_definition() -> None:
    registry = ToolRegistry()
    registry.register(value_tool())

    exported = registry.schemas()
    exported[0]["input_schema"]["required"].clear()

    assert registry.schemas()[0]["input_schema"]["required"] == ["value"]
