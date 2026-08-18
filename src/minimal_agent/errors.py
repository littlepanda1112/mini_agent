"""Runtime error types shared by internal modules."""

from __future__ import annotations

from typing import Any


class AgentError(Exception):
    """A controlled error that can be returned or written to a trace."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.details = details or {}
