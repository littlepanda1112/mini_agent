"""Core data exchanged between runtime modules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


def utc_now() -> datetime:
    return datetime.now(UTC)


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass(frozen=True)
class SessionKey:
    user_id: str
    session_id: str


@dataclass
class Session:
    key: SessionKey
    summary: str = ""
    version: int = 0
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)


@dataclass(frozen=True)
class Message:
    message_id: str
    key: SessionKey
    run_id: str
    role: MessageRole
    content: str
    created_at: datetime = field(default_factory=utc_now)


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ToolResult:
    call_id: str
    tool_name: str
    status: str
    output: Any | None = None
    error_code: str | None = None


@dataclass(frozen=True)
class RunResult:
    run_id: str
    answer: str
    steps: int
    status: str


@dataclass(frozen=True)
class TraceEvent:
    event_type: str
    run_id: str
    key: SessionKey
    step: int
    details: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
