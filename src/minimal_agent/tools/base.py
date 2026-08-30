from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from minimal_agent.models import ToolResult


@dataclass(frozen=True, slots=True)
class ToolContext:
    """描述工具调用所处的用户、会话、运行和步骤上下文。"""

    user_id: str
    session_id: str
    run_id: str
    step: int

    def idempotency_key(self, tool_name: str) -> str:
        return f"{self.run_id}:{self.step}:{tool_name}"


# 工具函数接收模型参数和当前上下文，并统一返回 ToolResult。
ToolHandler = Callable[[dict[str, Any], ToolContext], ToolResult]


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    """工具名称、能力描述、输入 Schema 和实际执行函数。"""

    name: str
    description: str
    input_schema: dict[str, Any]
    handler: ToolHandler
