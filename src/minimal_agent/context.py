"""Build and compact the bounded model context."""

import json
import re

from minimal_agent.models import Message, Session


SYSTEM_PROMPT = """你是一个智能助手，必须且只能返回一个 JSON 对象。
需要调用工具时，返回：
{"type":"tool_call","tool":{"name":"<tool_name>","arguments":{}},"reasoning_summary":"<brief_summary>"}
需要给出最终答案时，返回：
{"type":"final","answer":"<final_answer>","reasoning_summary":"<brief_summary>"}
不要使用 Markdown 代码块，也不要输出完整的隐藏思维过程。"""

PROTOCOL_CORRECTION = (
    "你上一次的回复不符合规定的 JSON 协议。"
    "请严格返回一个合法的 tool_call 或 final JSON 对象。"
)

_SECRET_PATTERN = re.compile(
    r"(?i)(api[_-]?key|authorization|token|password|secret|cookie)"
    r"[\"']?\s*[:=]\s*[\"']?([^\s,;}\"']+)"
)


class ContextManager:
    """Keep a deterministic summary plus the most recent full messages."""

    def __init__(
        self,
        *,
        # 最多发送20条近期消息
        max_messages: int = 20,
        # 压缩时至少保留最近8条原文
        keep_recent_messages: int | None = None,
        # 上下文估算字符数上限
        max_context_chars: int = 16_000,
        # 历史摘要上限
        max_summary_chars: int = 4_000,
        # 单条摘要上限
        max_summary_item_chars: int = 240,
        system_prompt: str = SYSTEM_PROMPT,
    ) -> None:
        if max_messages < 1:
            raise ValueError("max_messages must be at least 1")
        if keep_recent_messages is None:
            keep_recent_messages = min(8, max_messages)
        if not 1 <= keep_recent_messages <= max_messages:
            raise ValueError(
                "keep_recent_messages must be between 1 and max_messages"
            )
        if max_context_chars < 1 or max_summary_chars < 1:
            raise ValueError("context character limits must be positive")
        if max_summary_item_chars < 1:
            raise ValueError("max_summary_item_chars must be positive")
        if not system_prompt.strip():
            raise ValueError("system_prompt must not be blank")
        self._max_messages = max_messages
        self._keep_recent_messages = keep_recent_messages
        self._max_context_chars = max_context_chars
        self._max_summary_chars = max_summary_chars
        self._max_summary_item_chars = max_summary_item_chars
        self._system_prompt = system_prompt

    def compact_if_needed(self, session: Session) -> bool:
        
        # 1.先找没有被压缩的消息
        uncovered = self._uncovered_messages(session)
        # 2.判断是否需要压缩
        # 它估算当前上下文大小：
        estimated_chars = (
            len(self._system_prompt)
            + len(session.summary)
            + sum(len(message.content) for message in uncovered)
        )
        # 如果未压缩消息超过20条，或者字符数超过16000就压缩
        if (
            len(uncovered) <= self._max_messages
            and estimated_chars <= self._max_context_chars
        ):
            return False
        # 较早的消息总结summary
        candidates = uncovered[: -self._keep_recent_messages]
        if not candidates:
            return False

        self._ensure_sequences(session)
        candidates = self._uncovered_messages(session)[
            : -self._keep_recent_messages
        ]
        if not candidates:
            return False
        
        # 把旧消息转成固定格式的摘要
        additions = [self._summarize(message) for message in candidates]
        existing = session.summary.strip()
        # 合并已有的历史摘要
        if existing:
            summary = existing + "\n" + "\n".join(additions)
        else:
            summary = "[历史摘要]\n" + "\n".join(additions)
        # 将将总摘要限制在4000字符以内
        session.summary = self._limit_summary(summary)
        # 更新压缩进度
        session.summary_through_sequence = max(
            message.sequence or 0 for message in candidates
        )
        return True

    # 返回给模型的上下文：system prompt+历史摘要（如果有）+ 最近未压缩的20条信息
    def build(self, session: Session) -> list[dict[str, str]]:
        messages = [{"role": "system", "content": self._system_prompt}]
        if session.summary:
            messages.append({"role": "system", "content": session.summary})
        recent = self._uncovered_messages(session)[-self._max_messages :]
        messages.extend(
            {
                "role": message.role,
                "content": message.content,
                **(
                    {"tool_name": message.tool_name}
                    if message.tool_name is not None
                    else {}
                ),
            }
            for message in recent
        )
        return messages

    @staticmethod
    def _uncovered_messages(session: Session) -> list[Message]:
        return [
            message
            for message in session.messages
            if message.sequence is None
            or message.sequence > session.summary_through_sequence
        ]

    @staticmethod
    def _ensure_sequences(session: Session) -> None:
        next_sequence = max(
            (message.sequence or 0 for message in session.messages),
            default=0,
        )
        for message in session.messages:
            if message.sequence is None:
                next_sequence += 1
                message.sequence = next_sequence

    # 对于不同消息类型，进行不同格式化
    def _summarize(self, message: Message) -> str:
        content = self._safe_text(message.content)
        if message.role == "user":
            label = "用户请求"
        elif message.role == "assistant":
            label = "助手结论"
        else:
            label = f"工具 {message.tool_name or 'unknown'}"
            try:
                result = json.loads(message.content)
            except (json.JSONDecodeError, TypeError):
                result = None
            if isinstance(result, dict):
                label += " 成功" if result.get("ok") else " 失败"
                content = self._safe_text(
                    json.dumps(
                        result.get("data")
                        if result.get("ok")
                        else result.get("error"),
                        ensure_ascii=False,
                        default=str,
                    )
                )
        return f"- {label}：{content}"
    
    # 对于每条信息进行信息脱敏，清理格式，截断单条信息（最多保留240字符）
    def _safe_text(self, value: str) -> str:
        redacted = _SECRET_PATTERN.sub(r"\1=[REDACTED]", value)
        redacted = redacted.replace("Traceback (most recent call last):", "")
        normalized = " ".join(redacted.split())
        if len(normalized) <= self._max_summary_item_chars:
            return normalized
        return normalized[: self._max_summary_item_chars] + "…[已截断]"

    def _limit_summary(self, summary: str) -> str:
        if len(summary) <= self._max_summary_chars:
            return summary
        prefix = "[历史摘要]\n"
        return prefix + summary[-(self._max_summary_chars - len(prefix)) :]
