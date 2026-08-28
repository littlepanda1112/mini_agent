"""Deterministic in-memory weather tool for phase-one tests."""

from typing import Any

from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition


_WEATHER_BY_CITY: dict[str, dict[str, Any]] = {
    "上海": {"city": "上海", "condition": "雨", "temperature_c": 22},
    "北京": {"city": "北京", "condition": "晴", "temperature_c": 28},
    "深圳": {"city": "深圳", "condition": "多云", "temperature_c": 30},
}
_WEATHER_SCHEMA = {
    "type": "object",
    "properties": {"city": {"type": "string", "minLength": 1}},
    "required": ["city"],
    "additionalProperties": False,
}


def get_weather(city: str) -> dict[str, Any] | None:
    """Return fixed weather for an exact city name after trimming whitespace."""
    weather = _WEATHER_BY_CITY.get(city.strip())
    return dict(weather) if weather is not None else None


def weather_definition() -> ToolDefinition:
    return ToolDefinition(
        name="weather",
        description="Look up fixed offline weather data for an exact city name.",
        input_schema=_WEATHER_SCHEMA,
        handler=_weather_handler,
    )


def _weather_handler(
    arguments: dict[str, object], _context: ToolContext
) -> ToolResult:
    city = str(arguments["city"]).strip()
    weather = get_weather(city)
    if weather is None:
        return ToolResult(
            name="weather",
            ok=False,
            error=f"weather not found for city: {city}",
        )
    return ToolResult(name="weather", ok=True, data=weather)
