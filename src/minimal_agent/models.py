"""定义各模块之间交换的数据。"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4


@dataclass(slots=True)
class Message:
    """一条会话消息，角色只能是 user、assistant 或 tool。"""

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


@dataclass(slots=True)
class Session:
    """由 user_id 和 session_id 共同标识的会话及其历史摘要。"""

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


@dataclass(frozen=True, slots=True)
class ToolCall:
    """模型调用工具的决定，包括工具名、结构化参数和决策摘要。"""

    name: str
    arguments: dict[str, Any]
    reasoning_summary: str = ""


@dataclass(frozen=True, slots=True)
class ToolResult:
    """一次工具调用的统一执行结果。"""

    name: str
    ok: bool
    data: Any = None
    error: str | None = None

    def __post_init__(self) -> None:
        if not self.ok and (not isinstance(self.error, str) or not self.error):
            raise ValueError("failed tool result requires an error")


@dataclass(frozen=True, slots=True)
class FinalAnswer:
    """模型不再调用工具，直接给出最终回答。"""

    answer: str
    reasoning_summary: str = ""


# 模型输出严格限制为工具调用或最终回答。
ModelDecision = ToolCall | FinalAnswer


@dataclass(frozen=True, slots=True)
class RunResult:
    """AgentRuntime 最终返回给调用者的结果。"""

    run_id: str
    answer: str
    steps: int


@dataclass(frozen=True, slots=True)
class TraceEvent:
    """一次 Runtime 运行中产生的追踪事件。"""

    run_id: str
    event: str
    payload: dict[str, Any] = field(default_factory=dict)
