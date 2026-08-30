"""Model seam used by model-driven workflows."""

from collections.abc import Iterator
from typing import Any, Protocol, runtime_checkable

"""
所有模型 Adapter 都要接收：
- messages：当前对话上下文。
- tool_definitions：可用工具定义。
"""

# 之后接入模型不需要集成llm，只要有相同complete即可
class LLM(Protocol):
    def complete(
        self,
        messages: list[dict[str, str]],
        tool_definitions: list[dict[str, Any]],
    ) -> str:
        ...


@runtime_checkable
class StreamingLLM(Protocol):
    def complete_stream(
        self,
        messages: list[dict[str, str]],
        tool_definitions: list[dict[str, Any]],
    ) -> Iterator[str]:
        ...
