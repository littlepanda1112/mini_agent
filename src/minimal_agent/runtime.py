from dataclasses import asdict
import json
import re
from collections.abc import Callable
from typing import Any
from uuid import uuid4

from minimal_agent.context import ContextManager, PROTOCOL_CORRECTION
from minimal_agent.errors import (
    MaxStepsExceeded,
    ModelError,
    ProtocolError,
    StorageError,
    ToolError,
    ToolUnavailableError,
)
from minimal_agent.llm import LLM, StreamingLLM
from minimal_agent.locking import SessionLockManager
from minimal_agent.models import (
    FinalAnswer,
    Message,
    ModelDecision,
    RunResult,
    Session,
    ToolResult,
    TraceEvent,
)
from minimal_agent.protocol import parse_model_output
from minimal_agent.storage import SessionStore
from minimal_agent.tools import ToolContext, ToolRegistry
from minimal_agent.tracing import TraceSink


class AgentRuntime:
    """Drive model decisions until a final answer or controlled failure."""

    def __init__(
        self,
        llm: LLM,
        tools: ToolRegistry,
        sessions: SessionStore,
        trace: TraceSink,
        context: ContextManager | None = None,
        locks: SessionLockManager | None = None,
        max_steps: int = 8,
        lock_timeout: float | None = 30.0,
    ) -> None:
        self._llm = llm
        self._tools = tools
        self._sessions = sessions
        self._trace = trace
        self._context = context or ContextManager()
        self._locks = locks or SessionLockManager()
        self._max_steps = max_steps
        self._lock_timeout = lock_timeout

    def run(
        self,
        user_id: str,
        session_id: str,
        user_input: str,
        *,
        on_answer_chunk: Callable[[str], None] | None = None,
    ) -> RunResult:
        if not user_input.strip():
            raise ValueError("user_input must not be blank")

        # 每次运行都会随机生成一个run_id以便trace
        run_id = str(uuid4())

        with self._locks.acquire(
            user_id,
            session_id,
            timeout=self._lock_timeout,
        ):
            return self._run_locked(
                run_id,
                user_id,
                session_id,
                user_input,
                on_answer_chunk,
            )

    def _run_locked(
        self,
        run_id: str,
        user_id: str,
        session_id: str,
        user_input: str,
        on_answer_chunk: Callable[[str], None] | None,
    ) -> RunResult:
        step = 0
        try:
            self._record(
                run_id,
                "run_started",
                step=0,
                user_id=user_id,
                session_id=session_id,
            )
            session = self._sessions.load_or_create(user_id, session_id)
            self._record(run_id, "session_loaded", step=0)
            if self._context.compact_if_needed(session):
                self._save_session(
                    session,
                    run_id,
                    step=0,
                    reason="context_compaction",
                )
                self._record(
                    run_id,
                    "context_compacted",
                    step=0,
                    summary_through_sequence=(
                        session.summary_through_sequence
                    ),
                )
            session.messages.append(Message(role="user", content=user_input))
            self._save_session(
                session,
                run_id,
                step=0,
                reason="user_message",
            )
            print(f"\n>>> 用户输入\n{user_input}")
            
            request_protocol_correction = False
            protocol_errors = 0

            # 构建模型消息
            for step in range(1, self._max_steps + 1):
                step_label = {1: "第一次", 2: "第二次"}.get(step, f"第{step}次")
                messages = self._context.build(session)
                if request_protocol_correction:
                    messages.append(
                        {"role": "system", "content": PROTOCOL_CORRECTION}
                    )
                    print(f"\n>>> 正在进行{step_label}模型协议修正...")
                elif session.messages[-1].role == "tool":
                    print(f"\n>>> 正在进行{step_label}模型总结...")
                else:
                    print(f"\n>>> 正在进行{step_label}模型思考...")
                # 第一次请求模型，有两部分内容：
                # messages= System Prompt + 当前 Session 最近 20 条消息
                # tool_definitions= 当前注册的所有工具 Schema
                raw_output, answer_was_streamed = self._complete_model(
                    messages,
                    on_answer_chunk,
                )

                try:
                    decision = parse_model_output(raw_output)
                except ProtocolError:
                    protocol_errors += 1
                    if protocol_errors == 1:
                        print("*** 模型输出不符合协议，准备进行一次修正 ***")
                        request_protocol_correction = True
                        continue
                    raise

                request_protocol_correction = False
                self._record_model_decision(run_id, step, decision)

                if isinstance(decision, FinalAnswer):
                    if on_answer_chunk is None:
                        if step == 1:
                            print(">>> 模型未调用工具，直接回复。")
                        print(f"\n助手最终回复:\n{decision.answer}")
                    elif not answer_was_streamed:
                        on_answer_chunk(decision.answer)
                    session.messages.append(
                        Message(role="assistant", content=decision.answer)
                    )
                    self._save_session(
                        session,
                        run_id,
                        step=step,
                        reason="assistant_message",
                    )
                    self._record(run_id, "run_finished", step=step)
                    return RunResult(
                        run_id=run_id,
                        answer=decision.answer,
                        steps=step,
                    )

                print("*** 模型决定调用工具 ***")
                print(
                    f"  -> 调用工具: [{decision.name}] 参数: "
                    f"{json.dumps(decision.arguments, ensure_ascii=False)}"
                )
                self._record(
                    run_id,
                    "tool_started",
                    step=step,
                    tool_name=decision.name,
                )
                tool_result, tool_error = self._execute_tool(
                    decision.name,
                    decision.arguments,
                    ToolContext(
                        user_id=user_id,
                        session_id=session_id,
                        run_id=run_id,
                        step=step,
                    ),
                )
                tool_result_json = json.dumps(
                    asdict(tool_result),
                    ensure_ascii=False,
                    default=str,
                )
                short_result = (
                    f"{tool_result_json[:100]}..."
                    if len(tool_result_json) > 100
                    else tool_result_json
                )
                print(f"  <- 工具返回: {short_result}")
                session.messages.append(
                    Message(
                        role="tool",
                        tool_name=decision.name,
                        content=tool_result_json,
                    )
                )

                if tool_result.ok:
                    self._record(
                        run_id,
                        "tool_succeeded",
                        step=step,
                        tool_name=decision.name,
                    )
                else:
                    error_type = (
                        type(tool_error).__name__
                        if tool_error is not None
                        else "ToolResult"
                    )
                    self._record(
                        run_id,
                        "tool_failed",
                        step=step,
                        tool_name=decision.name,
                        error_type=error_type,
                        error=tool_result.error,
                    )
                self._save_session(
                    session,
                    run_id,
                    step=step,
                    reason="tool_message",
                )
                if not tool_result.ok:
                    if isinstance(tool_error, ToolUnavailableError):
                        tool_label = {
                            "search": "搜索",
                            "weather": "天气",
                        }.get(decision.name, decision.name)
                        answer = (
                            f"{tool_label}工具当前无法使用，"
                            "请检查 API 配置后重试。"
                        )
                        if on_answer_chunk is None:
                            print(f"\n助手最终回复:\n{answer}")
                        else:
                            on_answer_chunk(answer)
                        session.messages.append(
                            Message(role="assistant", content=answer)
                        )
                        self._save_session(
                            session,
                            run_id,
                            step=step,
                            reason="assistant_message",
                        )
                        self._record(run_id, "run_finished", step=step)
                        return RunResult(
                            run_id=run_id,
                            answer=answer,
                            steps=step,
                        )

            raise MaxStepsExceeded(
                f"runtime exceeded the maximum of {self._max_steps} steps"
            )
        except (ModelError, ProtocolError, StorageError, MaxStepsExceeded) as error:
            self._record(
                run_id,
                "run_failed",
                step=step,
                error_type=type(error).__name__,
            )
            raise

    def _complete_model(
        self,
        messages: list[dict[str, str]],
        on_answer_chunk: Callable[[str], None] | None,
    ) -> tuple[str, bool]:
        tool_schemas = self._tools.schemas()
        if on_answer_chunk is None or not isinstance(self._llm, StreamingLLM):
            return self._llm.complete(messages, tool_schemas), False

        decoder = _FinalAnswerStreamDecoder(on_answer_chunk)
        chunks: list[str] = []
        for chunk in self._llm.complete_stream(messages, tool_schemas):
            chunks.append(chunk)
            decoder.feed(chunk)
        return "".join(chunks), decoder.emitted

    def _execute_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        context: ToolContext,
    ) -> tuple[ToolResult, ToolError | None]:
        try:
            result = self._tools.execute(name, arguments, context)
        except ToolError as error:
            return (
                ToolResult(name=name, ok=False, error=str(error)),
                error,
            )
        return result, None

    def _record_model_decision(
        self,
        run_id: str,
        step: int,
        decision: ModelDecision,
    ) -> None:
        payload: dict[str, object] = {
            "step": step,
            "decision": "final" if isinstance(decision, FinalAnswer) else "tool_call",
            "reasoning_summary": decision.reasoning_summary,
        }
        if not isinstance(decision, FinalAnswer):
            payload["tool_name"] = decision.name
        self._trace.record(
            TraceEvent(run_id=run_id, event="model_decision", payload=payload)
        )

    def _save_session(
        self,
        session: Session,
        run_id: str,
        *,
        step: int,
        reason: str,
    ) -> None:
        self._sessions.save(session)
        self._record(
            run_id,
            "session_saved",
            step=step,
            reason=reason,
            version=session.version,
        )

    def _record(self, run_id: str, event: str, **payload: object) -> None:
        self._trace.record(
            TraceEvent(run_id=run_id, event=event, payload=dict(payload))
        )


_FINAL_PREFIX = re.compile(r'^\s*\{\s*"type"\s*:\s*"final"')
_ANSWER_FIELD = re.compile(r'"answer"\s*:\s*"')
_SIMPLE_JSON_ESCAPES = {
    '"': '"',
    "\\": "\\",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}


class _FinalAnswerStreamDecoder:
    """Emit decoded text from a streamed top-level final.answer field."""

    def __init__(self, emit: Callable[[str], None]) -> None:
        self._emit = emit
        self._buffer = ""
        self._position: int | None = None
        self._finished = False
        self.emitted = False

    def feed(self, chunk: str) -> None:
        if self._finished:
            return
        self._buffer += chunk
        if not _FINAL_PREFIX.search(self._buffer):
            return
        if self._position is None:
            answer_match = _ANSWER_FIELD.search(self._buffer)
            if answer_match is None:
                return
            self._position = answer_match.end()

        decoded: list[str] = []
        while self._position < len(self._buffer):
            character = self._buffer[self._position]
            if character == '"':
                self._finished = True
                self._position += 1
                break
            if character != "\\":
                decoded.append(character)
                self._position += 1
                continue

            escape = self._decode_escape(self._position)
            if escape is None:
                break
            value, consumed = escape
            decoded.append(value)
            self._position += consumed

        if decoded:
            self._emit("".join(decoded))
            self.emitted = True

    def _decode_escape(self, position: int) -> tuple[str, int] | None:
        if position + 1 >= len(self._buffer):
            return None
        marker = self._buffer[position + 1]
        if marker in _SIMPLE_JSON_ESCAPES:
            return _SIMPLE_JSON_ESCAPES[marker], 2
        if marker != "u" or position + 6 > len(self._buffer):
            return None

        try:
            codepoint = int(self._buffer[position + 2 : position + 6], 16)
        except ValueError:
            return None
        if 0xD800 <= codepoint <= 0xDBFF:
            if position + 12 > len(self._buffer):
                return None
            if self._buffer[position + 6 : position + 8] != "\\u":
                return None
            try:
                low = int(self._buffer[position + 8 : position + 12], 16)
            except ValueError:
                return None
            if not 0xDC00 <= low <= 0xDFFF:
                return None
            combined = 0x10000 + ((codepoint - 0xD800) << 10) + (low - 0xDC00)
            return chr(combined), 12
        return chr(codepoint), 6
