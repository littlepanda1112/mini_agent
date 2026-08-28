from minimal_agent.models import ToolResult
from minimal_agent.tools import ToolContext, create_default_registry


def test_default_registry_executes_all_offline_tools() -> None:
    registry = create_default_registry()
    context = ToolContext("user-a", "window-1", "run-1", step=1)

    assert [schema["name"] for schema in registry.schemas()] == [
        "calculator",
        "search",
        "weather",
    ]
    assert registry.execute(
        "calculator", {"expression": "6 * 7"}, context
    ) == ToolResult(name="calculator", ok=True, data=42)
    assert registry.execute("search", {"query": "Agent"}, context).ok is True
    assert registry.execute("weather", {"city": "北京"}, context) == ToolResult(
        name="weather",
        ok=True,
        data={"city": "北京", "condition": "晴", "temperature_c": 28},
    )
