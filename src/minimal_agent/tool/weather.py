"""Weather tool backed by AMap Web Service APIs."""

import os
from typing import Any
from dotenv import load_dotenv
import httpx


_GEOCODE_URL = "https://restapi.amap.com/v3/geocode/geo"
_WEATHER_URL = "https://restapi.amap.com/v3/weather/weatherInfo"
_REQUEST_TIMEOUT = 5.0

'''
例：
用户提问“北京天气怎么样”
tool得到location = “北京”
通过geo得到adcode = “11000”
用得到的adcode去查询天气
'''
# 加载 .env 文件
load_dotenv()

def get_current_weather(arguments: dict[str, Any]) -> str:
    """Return the current weather for the location supplied by an LLM tool call."""
    location = str(arguments.get("location", "")).strip()
    if not location:
        return "天气查询失败：location 不能为空。"

    api_key = os.getenv("AMAP_API_KEY")
    if not api_key:
        return "天气查询失败：未配置 AMAP_API_KEY。"

    geocode = _request_amap(
        _GEOCODE_URL,
        {
            "key": api_key,
            "address": location,
            "output": "JSON",
        },
    )
    if isinstance(geocode, str):
        return geocode

    geocodes = geocode.get("geocodes") or []
    if not geocodes or not geocodes[0].get("adcode"):
        return f"天气查询失败：无法识别地点“{location}”。"

    weather = _request_amap(
        _WEATHER_URL,
        {
            "key": api_key,
            "city": geocodes[0]["adcode"],
            "extensions": "base",
            "output": "JSON",
        },
    )
    if isinstance(weather, str):
        return weather

    lives = weather.get("lives") or []
    if not lives:
        return f"天气查询失败：没有“{location}”的实况天气数据。"

    live = lives[0]
    return (
        f"{live.get('city', location)}当前{live.get('weather', '未知')}，"
        f"气温{live.get('temperature', '未知')}℃，"
        f"湿度{live.get('humidity', '未知')}%，"
        f"{live.get('winddirection', '未知')}风{live.get('windpower', '未知')}级"
        f"（{live.get('reporttime', '未知时间')}更新）。"
    )


def _request_amap(url: str, params: dict[str, str]) -> dict[str, Any] | str:
    try:
        response = httpx.get(url, params=params, timeout=_REQUEST_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError):
        return "天气查询失败：高德天气服务暂时不可用。"

    if payload.get("status") != "1":
        message = payload.get("info") or "未知错误"
        return f"天气查询失败：高德接口返回 {message}。"

    return payload
