"""Bocha-backed search tool."""

import argparse
import json
import os

import httpx
from dotenv import load_dotenv

from minimal_agent.errors import ToolError, ToolUnavailableError
from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition

load_dotenv()
_BOCHA_SEARCH_URL = "https://api.bochaai.com/v1/web-search"
# 单次请求最多10s
_REQUEST_TIMEOUT_SECONDS = 10.0

# search mock data
# _SEARCH_INDEX: dict[str, tuple[dict[str, str], ...]] = {
#     "python": (
#         {
#             "title": "Python 官方文档",
#             "url": "https://docs.python.org/zh-cn/3/",
#             "snippet": "Python 是一种通用编程语言，强调代码可读性。",
#         },
#     ),
#     "agent": (
#         {
#             "title": "Agent 基础",
#             "url": "https://example.test/agent",
#             "snippet": (
#                 "Agent 通过模型决策、工具执行和结果回填完成任务。"
#             ),
#         },
#     ),
#     "天气": (
#         {
#             "title": "天气查询说明",
#             "url": "https://example.test/weather",
#             "snippet": "天气信息可以按城市查询当前状况。",
#         },
#     ),
# }

_SEARCH_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {
            "type": "string",
            "description": "搜索关键词",
            "minLength": 1,
        }
    },
    "required": ["query"],
    "additionalProperties": False,
}

# search mock
# def search(query: str) -> list[dict[str, str]]:
#     """Return fixed results whose topic occurs in the normalized query."""
#     normalized_query = query.strip().casefold()
#     return [
#         dict(result)
#         for topic, results in _SEARCH_INDEX.items()
#         if topic in normalized_query
#         for result in results
#     ]


def bocha_search(query: str, *, api_key: str) -> list[dict[str, str]]:
    """Query Bocha Web Search and normalize its provider-specific response."""
    try:
        response = httpx.post(
            _BOCHA_SEARCH_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "query": query,
                "freshness": "noLimit",
                "summary": True,
                "count": 5,
            },
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )
        if response.status_code in {401, 403}:
            raise ToolUnavailableError(
                "search service unavailable: invalid Bocha API key"
            )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise ToolError("Bocha search request failed") from error

    if str(payload.get("code")) in {"401", "403"}:
        raise ToolUnavailableError(
            "search service unavailable: invalid Bocha API key"
        )
    if payload.get("code") not in (None, 200):
        raise ToolError("Bocha search request failed")

    pages = payload.get("data", {}).get("webPages", {}).get("value", [])
    return [
        {
            "title": str(page.get("name", "")),
            "url": str(page.get("url", "")),
            "snippet": str(page.get("summary") or page.get("snippet") or ""),
        }
        for page in pages
        if isinstance(page, dict)
    ]


# If the offline mock is restored, define its ToolDefinition independently here.


def bocha_search_definition(
    api_key: str,
) -> ToolDefinition:
    """Build a search tool backed by Bocha Web Search."""
    def handler(
        arguments: dict[str, object], _context: ToolContext
    ) -> ToolResult:
        if not api_key.strip():
            raise ToolUnavailableError(
                "search service unavailable: BOCHA_API_KEY is not configured"
            )
        try:
            results = bocha_search(str(arguments["query"]), api_key=api_key)
        except ToolUnavailableError:
            raise
        except ToolError as error:
            # Provider failures are data for the model, not uncaught Runtime errors.
            return ToolResult(name="search", ok=False, error=str(error))
        return ToolResult(name="search", ok=True, data=results)

    return ToolDefinition(
        name="search",
        description="使用网络搜索引擎查询实时信息、新闻或报告。你不知道实时信息可以通过这个工具获取。",
        input_schema=_SEARCH_SCHEMA,
        handler=handler,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search the web with Bocha.")
    parser.add_argument("query", help="Keyword or phrase to search for")
    arguments = parser.parse_args()
    api_key = os.getenv("BOCHA_API_KEY", "")
    if not api_key.strip():
        parser.error("BOCHA_API_KEY must be set")
    print(
        json.dumps(
            bocha_search(arguments.query, api_key=api_key),
            ensure_ascii=False,
        )
    )
