"""Build the bounded model context used by the phase-one runtime."""

from minimal_agent.models import Session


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


class ContextManager:
    """Select the system instruction and the latest session messages."""

    def __init__(
        self,
        *,
        max_messages: int = 20,
        system_prompt: str = SYSTEM_PROMPT,
    ) -> None:
        if max_messages < 1:
            raise ValueError("max_messages must be at least 1")
        if not system_prompt.strip():
            raise ValueError("system_prompt must not be blank")
        self._max_messages = max_messages
        self._system_prompt = system_prompt

    # 它会添加 System Prompt，并截取当前 Session 最近 20 条消息
    def build(self, session: Session) -> list[dict[str, str]]:
        messages = [{"role": "system", "content": self._system_prompt}]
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
            for message in session.messages[-self._max_messages :]
        )
        return messages
