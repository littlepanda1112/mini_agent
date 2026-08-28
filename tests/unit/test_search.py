import pytest

from minimal_agent.errors import ToolError
from minimal_agent.models import ToolResult
from minimal_agent.tools import ToolContext, ToolRegistry
from minimal_agent.tools.search import search, search_definition


def test_search_returns_fixed_results_for_a_known_topic() -> None:
    assert search("Python") == [
        {
            "title": "Python 官方文档",
            "snippet": "Python 是一种通用编程语言，强调代码可读性。",
        }
    ]


def test_search_returns_multiple_topics_in_a_stable_order() -> None:
    assert search("Agent 和天气") == [
        {
            "title": "Agent 基础",
            "snippet": "Agent 通过模型决策、工具执行和结果回填完成任务。",
        },
        {
            "title": "天气查询说明",
            "snippet": "天气信息可以按城市查询当前状况。",
        },
    ]


def test_search_definition_runs_through_the_registry() -> None:
    registry = ToolRegistry()
    registry.register(search_definition())
    context = ToolContext("user-a", "window-1", "run-1", step=1)

    result = registry.execute("search", {"query": "  PYTHON  "}, context)

    assert result == ToolResult(name="search", ok=True, data=search("Python"))


def test_search_no_result_is_empty_and_deterministic() -> None:
    first = search("不存在的主题")
    second = search("不存在的主题")

    assert first == second == []
    assert first is not second


def test_search_schema_rejects_an_empty_query() -> None:
    registry = ToolRegistry()
    registry.register(search_definition())

    with pytest.raises(ToolError, match="query"):
        registry.execute(
            "search",
            {"query": ""},
            ToolContext("user-a", "window-1", "run-1", step=1),
        )
