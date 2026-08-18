"""Registration, lookup and argument validation for tools."""

from __future__ import annotations

from typing import Any

from jsonschema import ValidationError, validate

from minimal_agent.errors import AgentError
from minimal_agent.tools.base import ToolContext, ToolDefinition


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        if not tool.name:
            raise ValueError("tool name cannot be empty")
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def definitions(self) -> list[dict[str, Any]]:
        return [tool.model_definition() for tool in self._tools.values()]

    async def execute(
        self,
        *,
        name: str,
        arguments: dict[str, Any],
        context: ToolContext,
    ) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            raise AgentError("UNKNOWN_TOOL", f"unknown tool: {name}")
        try:
            validate(instance=arguments, schema=tool.input_schema)
        except ValidationError as error:
            raise AgentError(
                "INVALID_TOOL_ARGUMENTS",
                error.message,
                details={"tool": name},
            ) from error
        return await tool.handler(context, arguments)
