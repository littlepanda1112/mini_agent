import pytest

from minimal_agent.errors import ToolError
from minimal_agent.models import ToolResult
from minimal_agent.tools import ToolContext, ToolRegistry
from minimal_agent.tools.weather import get_weather, weather_definition


def test_weather_returns_fixed_data_for_a_known_city() -> None:
    assert get_weather("上海") == {
        "city": "上海",
        "condition": "雨",
        "temperature_c": 22,
    }


def test_weather_supports_the_fixed_city_dataset() -> None:
    assert get_weather(" 北京 ") == {
        "city": "北京",
        "condition": "晴",
        "temperature_c": 28,
    }
    assert get_weather("深圳") == {
        "city": "深圳",
        "condition": "多云",
        "temperature_c": 30,
    }


def test_weather_definition_runs_through_the_registry() -> None:
    registry = ToolRegistry()
    registry.register(weather_definition())
    context = ToolContext("user-a", "window-1", "run-1", step=1)

    result = registry.execute("weather", {"city": " 上海 "}, context)

    assert result == ToolResult(name="weather", ok=True, data=get_weather("上海"))


def test_unknown_city_returns_a_structured_failure() -> None:
    registry = ToolRegistry()
    registry.register(weather_definition())

    result = registry.execute(
        "weather",
        {"city": "杭州"},
        ToolContext("user-a", "window-1", "run-1", step=1),
    )

    assert result == ToolResult(
        name="weather",
        ok=False,
        error="weather not found for city: 杭州",
    )


def test_weather_schema_rejects_an_empty_city() -> None:
    registry = ToolRegistry()
    registry.register(weather_definition())

    with pytest.raises(ToolError, match="city"):
        registry.execute(
            "weather",
            {"city": ""},
            ToolContext("user-a", "window-1", "run-1", step=1),
        )


def test_weather_results_are_deterministic_copies() -> None:
    first = get_weather("上海")
    second = get_weather("上海")

    assert first == second
    assert first is not second
