"""AMap-backed weather tool."""

import argparse
import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv

from minimal_agent.errors import ToolError, ToolUnavailableError
from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition


# 高德需要先把城市转换为 adcode，再使用 adcode 查询实时天气。
# 例如：北京 → 110000 → 北京市实时天气。
_AMAP_GEOCODE_URL = "https://restapi.amap.com/v3/geocode/geo"
_AMAP_WEATHER_URL = "https://restapi.amap.com/v3/weather/weatherInfo"
_REQUEST_TIMEOUT_SECONDS = 10.0
_WEATHER_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {
            "type": "string", 
            "description": "城市名称，如北京、杭州",
            "minLength": 1
        }
    },
    "required": ["city"],
    "additionalProperties": False,
}


def get_weather_from_amap(city: str, *, api_key: str) -> dict[str, Any] | None:
    """Resolve a city to an adcode, then query AMap live weather."""
    city = city.strip()
    # 查询地理编码。
    geocode = _amap_get(
        _AMAP_GEOCODE_URL,
        {"key": api_key, "address": city, "output": "JSON"},
    )
    geocodes = geocode.get("geocodes") or []
    if not geocodes or not geocodes[0].get("adcode"):
        return None
    # 查询实时天气。
    weather = _amap_get(
        _AMAP_WEATHER_URL,
        {
            "key": api_key,
            "city": str(geocodes[0]["adcode"]),
            "extensions": "base",
            "output": "JSON",
        },
    )

    lives = weather.get("lives") or []
    if not lives:
        return None
    live = lives[0]
    return {
        "city": str(live.get("city") or city),
        "condition": str(live.get("weather") or ""),
        "temperature_c": _parse_temperature(live.get("temperature")),
    }


def _amap_get(url: str, params: dict[str, str]) -> dict[str, Any]:
    try:
        response = httpx.get(url, params=params, timeout=_REQUEST_TIMEOUT_SECONDS)
        if response.status_code in {401, 403}:
            raise ToolUnavailableError(
                "weather service unavailable: invalid AMap API key"
            )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise ToolError("AMap weather request failed") from error
    # 检查高德业务状态，而不仅是 HTTP 状态。
    if payload.get("status") != "1":
        if (
            str(payload.get("infocode")) == "10001"
            or payload.get("info") == "INVALID_USER_KEY"
        ):
            raise ToolUnavailableError(
                "weather service unavailable: invalid AMap API key"
            )
        raise ToolError("AMap weather request failed")
    return payload


# 将高德返回的温度字符串转换成适合输出的数值。
def _parse_temperature(value: object) -> int | float | str:
    try:
        number = float(str(value))
    except ValueError:
        return str(value or "")
    return int(number) if number.is_integer() else number


def amap_weather_definition(api_key: str) -> ToolDefinition:
    """Build a weather tool backed by AMap Web Service APIs."""
    def handler(
        arguments: dict[str, object], _context: ToolContext
    ) -> ToolResult:
        if not api_key.strip():
            raise ToolUnavailableError(
                "weather service unavailable: AMAP_API_KEY is not configured"
            )
        city = str(arguments["city"]).strip()
        try:
            weather = get_weather_from_amap(city, api_key=api_key)
        except ToolUnavailableError:
            raise
        except ToolError as error:
            return ToolResult(name="weather", ok=False, error=str(error))
        if weather is None:
            return ToolResult(
                name="weather",
                ok=False,
                error=f"weather not found for city: {city}",
            )
        return ToolResult(name="weather", ok=True, data=weather)

    return ToolDefinition(
        name="weather",
        description="查询指定城市或地区的天气情况。",
        input_schema=_WEATHER_SCHEMA,
        handler=handler,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Look up live weather with AMap.")
    parser.add_argument("city", help="City name to look up")
    arguments = parser.parse_args()
    load_dotenv()
    api_key = os.getenv("AMAP_API_KEY", "")
    if not api_key.strip():
        parser.error("AMAP_API_KEY must be set")
    print(
        json.dumps(
            get_weather_from_amap(arguments.city, api_key=api_key),
            ensure_ascii=False,
        )
    )
