"""Stable tool contracts and registry."""

import os

from dotenv import load_dotenv

from minimal_agent.tools.base import ToolContext, ToolDefinition, ToolHandler
from minimal_agent.tools.registry import ToolRegistry
from minimal_agent.tools.todo import todo_definitions


def create_default_registry(
    *,
    bocha_api_key: str | None = None,
    amap_api_key: str | None = None,
) -> ToolRegistry:
    """Build the default registry with live search and weather tools."""
    if bocha_api_key is None or amap_api_key is None:
        load_dotenv()
    if bocha_api_key is None:
        bocha_api_key = os.getenv("BOCHA_API_KEY", "")
    if amap_api_key is None:
        amap_api_key = os.getenv("AMAP_API_KEY", "")
    return create_api_registry(
        bocha_api_key=bocha_api_key,
        amap_api_key=amap_api_key,
    )


def create_api_registry(
    *,
    bocha_api_key: str,
    amap_api_key: str,
) -> ToolRegistry:
    """Build a registry backed by Bocha Search and AMap Weather."""
    from minimal_agent.tools.calculator import calculator_definition
    from minimal_agent.tools.search import bocha_search_definition
    from minimal_agent.tools.weather import amap_weather_definition

    registry = ToolRegistry()
    registry.register(calculator_definition())
    registry.register(bocha_search_definition(bocha_api_key))
    registry.register(amap_weather_definition(amap_api_key))
    return registry


__all__ = [
    "ToolContext",
    "ToolDefinition",
    "ToolHandler",
    "ToolRegistry",
    "create_api_registry",
    "create_default_registry",
    "todo_definitions",
]
