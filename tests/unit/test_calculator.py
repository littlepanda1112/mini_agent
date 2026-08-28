import os
from pathlib import Path
import pytest
import subprocess
import sys

from minimal_agent.models import ToolResult
from minimal_agent.tools import ToolContext, ToolRegistry
from minimal_agent.tools.calculator import calculate, calculator_definition


def test_calculates_arithmetic_with_operator_precedence() -> None:
    assert calculate("1 + 2 * 3") == 7


def test_calculates_parentheses_decimals_and_unary_signs() -> None:
    assert calculate("-(1.5 + 2.5) / +2") == -2.0


@pytest.mark.parametrize(
    "expression",
    ["", "value + 1", "abs(-1)", "[1, 2]", "2 ** 3", "(1).__class__"],
)
def test_rejects_unsupported_expressions(expression: str) -> None:
    with pytest.raises(ValueError, match="unsupported expression"):
        calculate(expression)


def test_module_main_calculates_a_command_line_expression() -> None:
    project_root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "minimal_agent.tools.calculator",
            "(1 + 2) * 3",
        ],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "PYTHONPATH": str(project_root / "src")},
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "9"
    assert result.stderr == ""


def test_calculator_definition_runs_through_the_registry() -> None:
    registry = ToolRegistry()
    registry.register(calculator_definition())
    context = ToolContext("user-a", "window-1", "run-1", step=1)

    result = registry.execute("calculator", {"expression": "1 + 2 * 3"}, context)

    assert result == ToolResult(name="calculator", ok=True, data=7)


@pytest.mark.parametrize(
    ("expression", "error"),
    [("1 / 0", "division by zero"), ("abs(1)", "unsupported expression")],
)
def test_calculator_tool_returns_controlled_failures(expression, error) -> None:
    registry = ToolRegistry()
    registry.register(calculator_definition())
    context = ToolContext("user-a", "window-1", "run-1", step=1)

    result = registry.execute("calculator", {"expression": expression}, context)

    assert result == ToolResult(name="calculator", ok=False, error=error)
