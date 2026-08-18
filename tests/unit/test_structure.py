from minimal_agent import AgentRuntime
from minimal_agent.llm import ScriptedLLM
from minimal_agent.storage import MemorySessionStore
from minimal_agent.tools import ToolRegistry
from minimal_agent.tracing import MemoryTraceSink


def test_runtime_dependencies_can_be_assembled() -> None:
    runtime = AgentRuntime(
        llm=ScriptedLLM([]),
        tools=ToolRegistry(),
        sessions=MemorySessionStore(),
        trace=MemoryTraceSink(),
    )

    assert runtime.max_steps == 8
    assert runtime.tools.definitions() == []


def test_runtime_rejects_invalid_step_limit() -> None:
    try:
        AgentRuntime(
            llm=ScriptedLLM([]),
            tools=ToolRegistry(),
            sessions=MemorySessionStore(),
            trace=MemoryTraceSink(),
            max_steps=0,
        )
    except ValueError as error:
        assert str(error) == "max_steps must be at least 1"
    else:
        raise AssertionError("expected max_steps validation to fail")
