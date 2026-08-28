from minimal_agent.llm import ScriptedLLM
from minimal_agent.models import ToolCall, ToolResult
from minimal_agent.protocol import parse_model_output
from minimal_agent.tools import ToolContext, ToolRegistry
from minimal_agent.tools.calculator import calculator_definition


def test_model_tool_call_executes_the_registered_calculator() -> None:
    registry = ToolRegistry()
    registry.register(calculator_definition())
    llm = ScriptedLLM(
        [
            {
                "type": "tool_call",
                "reasoning_summary": "需要计算表达式",
                "tool": {
                    "name": "calculator",
                    "arguments": {"expression": "(10 + 2) / 3"},
                },
            }
        ]
    )
    messages = [{"role": "user", "content": "计算 (10 + 2) / 3"}]

    decision = parse_model_output(llm.complete(messages, registry.schemas()))

    assert decision == ToolCall(
        name="calculator",
        arguments={"expression": "(10 + 2) / 3"},
        reasoning_summary="需要计算表达式",
    )
    result = registry.execute(
        decision.name,
        decision.arguments,
        ToolContext("user-a", "window-1", "run-1", step=1),
    )
    assert result == ToolResult(name="calculator", ok=True, data=4.0)
    assert llm.calls[0]["tool_definitions"] == registry.schemas()
