"""Append-only JSONL trace sink with recursive secret redaction."""

from datetime import date, datetime, timezone
import json
from pathlib import Path
from threading import Lock
from typing import Any

from minimal_agent.errors import StorageError
from minimal_agent.models import TraceEvent


_SENSITIVE_KEYS = {
    "api_key",
    "authorization",
    "token",
    "password",
    "secret",
    "cookie",
}


class JsonlTraceSink:
    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._lock = Lock()
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError("could not initialize JSONL trace") from error

    def record(self, event: TraceEvent) -> None:
        document = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "run_id": event.run_id,
            "event": event.event,
            "payload": _safe_value(event.payload),
        }
        line = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
        try:
            with self._lock:
                with self._path.open("a", encoding="utf-8") as output:
                    output.write(line + "\n")
                    output.flush()
        except OSError as error:
            raise StorageError("could not append JSONL trace") from error


def _safe_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): (
                "[REDACTED]"
                if str(key).casefold() in _SENSITIVE_KEYS
                else _safe_value(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple, set)):
        return [_safe_value(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return f"<{type(value).__name__}>"
