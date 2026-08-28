"""Stable tool contracts and registry."""

from minimal_agent.tools.base import ToolContext, ToolDefinition, ToolHandler
from minimal_agent.tools.registry import ToolRegistry


def create_default_registry() -> ToolRegistry:
    """Build the phase-one registry containing only deterministic tools."""
    from minimal_agent.tools.calculator import calculator_definition
    from minimal_agent.tools.search import search_definition
    from minimal_agent.tools.weather import weather_definition

    registry = ToolRegistry()
    registry.register(calculator_definition())
    registry.register(search_definition())
    registry.register(weather_definition())
    return registry


__all__ = [
    "ToolContext",
    "ToolDefinition",
    "ToolHandler",
    "ToolRegistry",
    "create_default_registry",
]
