"""Command-line entry point for the Qwen-backed AgentRuntime."""

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys
from uuid import uuid4

from minimal_agent.errors import AgentError
from minimal_agent.llm import QwenLLM
from minimal_agent.runtime import AgentRuntime
from minimal_agent.storage import SQLiteStore
from minimal_agent.tools import create_default_registry, todo_definitions
from minimal_agent.tracing import JsonlTraceSink


# 将模型、记忆、工具和 Trace 以及最大步数组装成完整 Runtime。
def create_runtime(*, max_steps: int = 8) -> AgentRuntime:
    data_directory = Path("data")
    store = SQLiteStore(data_directory / "minimal-agent.db")
    registry = create_default_registry()
    for definition in todo_definitions(store):
        registry.register(definition)
    return AgentRuntime(
        llm=QwenLLM.from_env(),
        tools=registry,
        sessions=store,
        trace=JsonlTraceSink(data_directory / "traces.jsonl"),
        max_steps=max_steps,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the minimal AgentRuntime with Qwen."
    )
    parser.add_argument(
        "query",
        nargs="*",
        help="Question to ask. Omit it to enter interactive mode.",
    )
    parser.add_argument("--user-id", default="cli-user")
    parser.add_argument(
        "--session-id",
        help="Session ID. Omit it to create a new session for this CLI window.",
    )
    parser.add_argument("--max-steps", type=_positive_int, default=8)
    arguments = parser.parse_args(argv)
    session_id = arguments.session_id or f"cli-{uuid4().hex}"

    try:
        runtime = create_runtime(max_steps=arguments.max_steps)
    except (AgentError, ValueError) as error:
        print(f"启动失败: {error}", file=sys.stderr)
        return 1

    query = " ".join(arguments.query).strip()
    if query:
        return _run_once(
            runtime,
            arguments.user_id,
            session_id,
            query,
        )
    return _run_interactively(
        runtime,
        arguments.user_id,
        session_id,
    )


def _run_once(
    runtime: AgentRuntime,
    user_id: str,
    session_id: str,
    query: str,
) -> int:
    answer_stream = _AnswerStreamWriter()
    try:
        runtime.run(
            user_id,
            session_id,
            query,
            on_answer_chunk=answer_stream.write,
        )
    except (AgentError, ValueError) as error:
        answer_stream.finish()
        print(f"运行失败: {error}", file=sys.stderr)
        return 1
    answer_stream.finish()
    return 0


def _run_interactively(
    runtime: AgentRuntime,
    user_id: str,
    session_id: str,
) -> int:
    print("Minimal Agent 已启动。输入 exit 或 quit 退出。")
    while True:
        try:
            query = input("\n你> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            return 0

        if query.lower() in {"exit", "quit"}:
            print("已退出。")
            return 0
        if not query:
            continue
        _run_once(runtime, user_id, session_id, query)


def _positive_int(raw_value: str) -> int:
    value = int(raw_value)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


class _AnswerStreamWriter:
    def __init__(self) -> None:
        self._started = False

    def write(self, chunk: str) -> None:
        if not self._started:
            print("\n助手最终回复:")
            self._started = True
        print(chunk, end="", flush=True)

    def finish(self) -> None:
        if self._started:
            print()


if __name__ == "__main__":
    raise SystemExit(main())
