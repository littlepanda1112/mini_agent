"""Todo tools backed by an injected TodoStore."""

from dataclasses import asdict
from datetime import datetime
from typing import Any

from minimal_agent.errors import StorageError, ToolError
from minimal_agent.models import TodoItem, ToolResult
from minimal_agent.storage.base import TodoStore
from minimal_agent.tools.base import ToolContext, ToolDefinition


def todo_definitions(store: TodoStore) -> list[ToolDefinition]:
    def add(arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        content = arguments["content"].strip()
        if not content:
            raise ToolError("todo content must not be blank")
        try:
            item = store.add(
                context.user_id,
                context.session_id,
                content,
                context.idempotency_key("todo_add"),
            )
        except StorageError as error:
            raise ToolError(str(error)) from error
        return ToolResult(name="todo_add", ok=True, data=_todo_data(item))

    def list_items(
        arguments: dict[str, Any], context: ToolContext
    ) -> ToolResult:
        status = arguments.get("status", "pending")
        try:
            items = store.list(context.user_id, context.session_id)
        except StorageError as error:
            raise ToolError(str(error)) from error
        if status != "all":
            items = [item for item in items if item.status == status]
        return ToolResult(
            name="todo_list",
            ok=True,
            data=[_todo_data(item) for item in items],
        )

    def complete(arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        try:
            item = store.complete(
                context.user_id,
                context.session_id,
                arguments["todo_id"],
            )
        except StorageError as error:
            raise ToolError(str(error)) from error
        return ToolResult(
            name="todo_complete",
            ok=True,
            data=_todo_data(item),
        )

    return [
        ToolDefinition(
            name="todo_add",
            description="Add one Todo item to the current conversation session.",
            input_schema={
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 500,
                    }
                },
                "required": ["content"],
                "additionalProperties": False,
            },
            handler=add,
        ),
        ToolDefinition(
            name="todo_list",
            description="List Todo items in the current conversation session.",
            input_schema={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["pending", "completed", "all"],
                    }
                },
                "additionalProperties": False,
            },
            handler=list_items,
        ),
        ToolDefinition(
            name="todo_complete",
            description="Complete one Todo item in the current conversation session.",
            input_schema={
                "type": "object",
                "properties": {
                    "todo_id": {"type": "string", "minLength": 1}
                },
                "required": ["todo_id"],
                "additionalProperties": False,
            },
            handler=complete,
        ),
    ]


def _todo_data(item: TodoItem) -> dict[str, Any]:
    data = asdict(item)
    for key, value in data.items():
        if isinstance(value, datetime):
            data[key] = value.isoformat()
    return data
