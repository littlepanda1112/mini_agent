from copy import deepcopy
from typing import Any

from jsonschema import ValidationError, validators
from jsonschema.exceptions import SchemaError

from minimal_agent.errors import ToolError, ToolRegistrationError
from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition


class ToolRegistry:
    """负责工具注册、Schema 导出、参数校验和执行。"""

    def __init__(self) -> None:
        self._definitions: dict[str, ToolDefinition] = {}

    # 工具名称和描述不能为空，handler 必须可调用，Schema 必须合法。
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

    # 只向模型暴露工具名称、描述和输入 Schema，不暴露 handler。
    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "name": definition.name,
                "description": definition.description,
                "input_schema": deepcopy(definition.input_schema),
            }
            for definition in self._definitions.values()
        ]

    # 执行前先查找工具并校验参数。
    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        context: ToolContext,
    ) -> ToolResult:
        # 1. 根据 name 查找 ToolDefinition
        definition = self._definitions.get(name)
        if definition is None:
            raise ToolError(f"unknown tool: {name}")
        # 2. 使用 input_schema 校验 arguments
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
            # 3. 调用 handler(arguments, context)
            result = definition.handler(arguments, context)
        except ToolError:
            raise
        except Exception as error:
            raise ToolError(f"tool {name} failed: {error}") from error
        # 4. 检查 handler 是否返回 ToolResult
        if not isinstance(result, ToolResult):
            raise ToolError(f"tool {name} returned an invalid result")
        return result
