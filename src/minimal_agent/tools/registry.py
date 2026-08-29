from copy import deepcopy
from typing import Any

from jsonschema import ValidationError, validators
from jsonschema.exceptions import SchemaError

from minimal_agent.errors import ToolError, ToolRegistrationError
from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition

"""
    工具的注册
"""
class ToolRegistry:
    def __init__(self) -> None:
        self._definitions: dict[str, ToolDefinition] = {}

    # 定义工具名称不能为空，描述不能为空，handler必须可调用，schema必须合法
    def register(self, definition: ToolDefinition) -> None:
        if not definition.name.strip():
            raise ToolRegistrationError("tool name must not be empty")
        if not definition.description.strip():
            raise ToolRegistrationError("tool description must not be empty")
        if not callable(definition.handler):
            raise ToolRegistrationError("tool handler must be callable")
        try:
            validators.validator_for(definition.input_schema).check_schema(
                definition.input_schema
            )
        except (AttributeError, SchemaError, TypeError) as error:
            raise ToolRegistrationError("tool input_schema is invalid") from error
        if definition.name in self._definitions:
            raise ToolRegistrationError(
                f"tool name is already registered: {definition.name}"
            )

        self._definitions[definition.name] = ToolDefinition(
            name=definition.name,
            description=definition.description,
            input_schema=deepcopy(definition.input_schema),
            handler=definition.handler,
        )

    # 返回,只返回工具名称、描述和输入的schemas
    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "name": definition.name,
                "description": definition.description,
                "input_schema": deepcopy(definition.input_schema),
            }
            for definition in self._definitions.values()
        ]
        
    # 执行前参数校验
    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        context: ToolContext,
    ) -> ToolResult:
        definition = self._definitions.get(name)
        if definition is None:
            raise ToolError(f"unknown tool: {name}")

        validator = validators.validator_for(definition.input_schema)(
            definition.input_schema
        )
        try:
            validator.validate(arguments)
        except ValidationError as error:
            location = error.json_path
            raise ToolError(
                f"invalid arguments for {name} at {location}: {error.message}"
            ) from error

        try:
            result = definition.handler(arguments, context)
        except ToolError:
            raise
        except Exception as error:
            raise ToolError(f"tool {name} failed: {error}") from error

        if not isinstance(result, ToolResult):
            raise ToolError(f"tool {name} returned an invalid result")
        return result
