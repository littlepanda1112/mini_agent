"""Model seam used by model-driven workflows."""

from collections.abc import Iterator
from typing import Any, Protocol, runtime_checkable


# 之后接入其他模型时，只需要实现相同的 complete 接口。
class LLM(Protocol):
    """接收当前消息和工具定义，返回一条完整模型决策。"""

    def complete(
        self,
        messages: list[dict[str, str]],
        tool_definitions: list[dict[str, Any]],
    ) -> str:
        ...


@runtime_checkable
class StreamingLLM(Protocol):
    """接收当前消息和工具定义，流式返回一条完整模型决策。"""

    def complete_stream(
        self,
        messages: list[dict[str, str]],
        tool_definitions: list[dict[str, Any]],
    ) -> Iterator[str]:
        ...
