"""计算器工具"""
import argparse
import ast
import operator
from collections.abc import Callable

from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition


# 利用 AST 白名单递归计算，避免变量访问、函数调用等。
_BINARY_OPERATORS: dict[
    type[ast.operator], Callable[[int | float, int | float], int | float]
] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[int | float], int | float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
# 对参数的约束，后面定义工具的时候会用到。
_CALCULATOR_SCHEMA = {
    "type": "object",
    "properties": {
        "expression": {"type": "string","description": "要计算的数学表达式，如 '12 * 34 + 5'"}
    },
    "required": ["expression"],
    "additionalProperties": False,
}


# 解析表达式。
def calculate(expression: str) -> int | float:
    """Evaluate a basic arithmetic expression without using ``eval``."""
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError) as error:
        raise ValueError("unsupported expression") from error
    return _evaluate(tree.body)


# 利用白名单中的运算符进行递归计算。
def _evaluate(node: ast.expr) -> int | float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp):
        operation = _BINARY_OPERATORS.get(type(node.op))
        if operation is not None:
            return operation(_evaluate(node.left), _evaluate(node.right))
    if isinstance(node, ast.UnaryOp):
        operation = _UNARY_OPERATORS.get(type(node.op))
        if operation is not None:
            return operation(_evaluate(node.operand))
    raise ValueError("unsupported expression")


# 定义工具的能力和输入 Schema。
def calculator_definition() -> ToolDefinition:
    return ToolDefinition(
        name="calculator",
        description="执行数学计算。",
        input_schema=_CALCULATOR_SCHEMA,
        handler=_calculator_handler,
    )


# 将统一工具输入交给 calculate()，再包装成 ToolResult。
def _calculator_handler(
    arguments: dict[str, object], _context: ToolContext
) -> ToolResult:
    try:
        # ToolRegistry 已通过 Schema 保证 expression 存在且类型正确。
        result = calculate(str(arguments["expression"]))
    except ZeroDivisionError:
        return ToolResult(name="calculator", ok=False, error="division by zero")
    except ValueError as error:
        return ToolResult(name="calculator", ok=False, error=str(error))
    return ToolResult(name="calculator", ok=True, data=result)




if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Safely evaluate basic arithmetic.")
    parser.add_argument("expression", help="Arithmetic expression to evaluate")
    arguments = parser.parse_args()
    print(calculate(arguments.expression))
