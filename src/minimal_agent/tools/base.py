from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from minimal_agent.models import ToolResult

"""
    描述一次工具调用所处的运行环境，在trace中会用到
"""
@dataclass(frozen=True, slots=True)
class ToolContext:
    user_id: str
    session_id: str
    run_id: str
    step: int

    def idempotency_key(self, tool_name: str) -> str:
        return f"{self.run_id}:{self.step}:{tool_name}"

"""
    一个工具函数必须：
    接收两个参数：
        arguments：模型传入的工具参数
        context：当前用户、会话、运行 ID、步骤等上下文

    返回一个 ToolResult
"""
ToolHandler = Callable[[dict[str, Any], ToolContext], ToolResult]

"""
    定义一个工具的完整注册信息，包括：
    name：工具名（模型调用时使用的名字）
    description：工具的能力说明
    input_schema：Json schema参数定义
    handler：真正执行工具的函数
"""
@dataclass(frozen=True, slots=True)
class ToolDefinition:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: ToolHandler
