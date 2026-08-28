"""Deterministic in-memory search tool for phase-one tests."""

from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition


_SEARCH_INDEX: dict[str, tuple[dict[str, str], ...]] = {
    "python": (
        {
            "title": "Python 官方文档",
            "snippet": "Python 是一种通用编程语言，强调代码可读性。",
        },
    ),
    "agent": (
        {
            "title": "Agent 基础",
            "snippet": "Agent 通过模型决策、工具执行和结果回填完成任务。",
        },
    ),
    "天气": (
        {
            "title": "天气查询说明",
            "snippet": "天气信息可以按城市查询当前状况。",
        },
    ),
}
_SEARCH_SCHEMA = {
    "type": "object",
    "properties": {"query": {"type": "string", "minLength": 1}},
    "required": ["query"],
    "additionalProperties": False,
}


def search(query: str) -> list[dict[str, str]]:
    """Return fixed results whose topic occurs in the normalized query."""
    normalized_query = query.strip().casefold()
    return [
        dict(result)
        for topic, results in _SEARCH_INDEX.items()
        if topic in normalized_query
        for result in results
    ]


def search_definition() -> ToolDefinition:
    return ToolDefinition(
        name="search",
        description="Search a fixed offline dataset by keyword.",
        input_schema=_SEARCH_SCHEMA,
        handler=_search_handler,
    )


def _search_handler(
    arguments: dict[str, object], _context: ToolContext
) -> ToolResult:
    return ToolResult(
        name="search",
        ok=True,
        data=search(str(arguments["query"])),
    )
