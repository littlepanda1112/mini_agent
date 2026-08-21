from minimal_agent.tool.calculator import calculate
from minimal_agent.tool.search import web_search
from minimal_agent.tool.weather import get_current_weather


def calculate_tool(arguments):
    return str(calculate(arguments["expression"]))


# 建立函数名到实际函数的映射
FUNCTION_MAP = {
    "get_current_weather": get_current_weather,
    "calculate": calculate_tool,
    "web_search": web_search
}

# 定义工具元数据 (Schema)
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_weather",
            "description": "查询指定城市或地区的天气情况。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "城市名称，如北京、杭州"}
                },
                "required": ["location"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "执行数学计算。",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "要计算的数学表达式，如 '12 * 34 + 5'"}
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "使用网络搜索引擎查询实时信息、新闻或报告。你不知道实时信息可以通过这个工具获取",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"}
                },
                "required": ["query"]
            }
        }
    }
]
