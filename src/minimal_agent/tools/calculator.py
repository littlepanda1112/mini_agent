import argparse
import ast
import operator
from collections.abc import Callable

from minimal_agent.models import ToolResult
from minimal_agent.tools.base import ToolContext, ToolDefinition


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
_CALCULATOR_SCHEMA = {
    "type": "object",
    "properties": {
        "expression": {"type": "string"}
    },
    "required": ["expression"],
    "additionalProperties": False,
}


def calculate(expression: str) -> int | float:
    """Evaluate a basic arithmetic expression without using ``eval``."""
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError) as error:
        raise ValueError("unsupported expression") from error
    return _evaluate(tree.body)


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


def calculator_definition() -> ToolDefinition:
    return ToolDefinition(
        name="calculator",
        description="Safely evaluate an expression using +, -, *, / and parentheses.",
        input_schema=_CALCULATOR_SCHEMA,
        handler=_calculator_handler,
    )


def _calculator_handler(
    arguments: dict[str, object], _context: ToolContext
) -> ToolResult:
    try:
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
