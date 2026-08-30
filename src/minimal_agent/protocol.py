"""解析模型的 tool_call / final JSON 输出协议。"""

import json
from typing import Any

from minimal_agent.errors import ProtocolError
from minimal_agent.models import FinalAnswer, ModelDecision, ToolCall



def parse_model_output(raw_output: str | dict[str, Any]) -> ModelDecision:
    # 检查是否是合法的json
    try:
        payload = json.loads(raw_output) if isinstance(raw_output, str) else raw_output
    except json.JSONDecodeError as error:
        raise ProtocolError("model output is not valid JSON") from error

    if not isinstance(payload, dict):
        raise ProtocolError("model output must be a JSON object")

    reasoning_summary = payload.get("reasoning_summary", "")
    if not isinstance(reasoning_summary, str):
        raise ProtocolError("reasoning_summary must be a string")

    # 构造finalAnswer or toolCall
    output_type = payload.get("type")
    # 如果模型判断不需要调用工具就直接返回final
    if output_type == "final":
        answer = payload.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise ProtocolError("final output requires a non-empty answer")
        return FinalAnswer(answer=answer, reasoning_summary=reasoning_summary)
    
    # 如果模型判断
    if output_type == "tool_call":
        tool = payload.get("tool")
        if not isinstance(tool, dict):
            raise ProtocolError("tool_call output requires a tool object")
        name = tool.get("name")
        arguments = tool.get("arguments")
        if not isinstance(name, str) or not name.strip():
            raise ProtocolError("tool_call requires a non-empty tool name")
        if not isinstance(arguments, dict):
            raise ProtocolError("tool_call arguments must be an object")
        return ToolCall(
            name=name,
            arguments=arguments,
            reasoning_summary=reasoning_summary,
        )

    raise ProtocolError("model output type must be 'tool_call' or 'final'")
