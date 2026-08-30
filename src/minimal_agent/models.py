from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4
"""
    定义各模块交换的数据
"""

"""
    一条会话消息的结构，消息类型只有这三种
"""
@dataclass(slots=True)
class Message:
    role: Literal["user", "assistant", "tool"]
    content: str
    tool_name: str | None = None
    message_id: str = field(default_factory=lambda: uuid4().hex, compare=False)
    sequence: int | None = field(default=None, compare=False)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc),
        compare=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.content, str):
            raise TypeError("message content must be a string")
        if self.created_at.tzinfo is None:
            raise ValueError("message created_at must include a timezone")
"""
    一个会话窗口，userId和sessionId共同决定会话的身份
    message：历史消息
    summary：压缩后的历史摘要
"""
@dataclass(slots=True)
class Session:
    user_id: str
    session_id: str
    messages: list[Message] = field(default_factory=list)
    summary: str = ""
    summary_through_sequence: int = 0
    version: int = 0


@dataclass(frozen=True, slots=True)
class TodoItem:
    todo_id: str
    user_id: str
    session_id: str
    content: str
    status: Literal["pending", "completed"]
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError("todo content must not be blank")
        if self.status not in {"pending", "completed"}:
            raise ValueError("todo status must be pending or completed")
        if self.created_at.tzinfo is None or self.updated_at.tzinfo is None:
            raise ValueError("todo timestamps must include a timezone")
"""
    模型决定调用工具
    name：工具名称
    arguments：结构化参数
    reasoning_summary：简要决策说明
"""
@dataclass(frozen=True, slots=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]
    reasoning_summary: str = ""

"""
    一次工具执行结果
    name：工具名称

"""
@dataclass(frozen=True, slots=True)
class ToolResult:
    name: str
    ok: bool
    data: Any = None
    error: str | None = None

    def __post_init__(self) -> None:
        if not self.ok and (not isinstance(self.error, str) or not self.error):
            raise ValueError("failed tool result requires an error")

"""
    表示模型不再调用工具、直接给出最终回答
"""
@dataclass(frozen=True, slots=True)
class FinalAnswer:
    answer: str
    reasoning_summary: str = ""

"""
    模型的输出严格控制为两类:调用工具或者给出最终答案。
"""
ModelDecision = ToolCall | FinalAnswer

"""
    Agent Runtime 最终返回给外部调用者的结果
"""
@dataclass(frozen=True, slots=True)
class RunResult:
    run_id: str
    answer: str
    steps: int

"""
    一条运行追踪事件
"""
@dataclass(frozen=True, slots=True)
class TraceEvent:
    run_id: str
    event: str
    payload: dict[str, Any] = field(default_factory=dict)
