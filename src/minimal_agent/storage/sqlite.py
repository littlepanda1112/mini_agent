"""SQLite-backed session and Todo persistence."""

from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from uuid import uuid4

from minimal_agent.errors import ConcurrencyError, StorageError
from minimal_agent.models import Message, Session, TodoItem


_SCHEMA_VERSION = 1


class SQLiteStore:
    """Persist sessions, append-only messages, and scoped Todo items."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._initialize()
        except sqlite3.Error as error:
            raise StorageError("could not initialize SQLite storage") from error

    def load_or_create(self, user_id: str, session_id: str) -> Session:
        now = _utc_now_text()
        try:
            with self._connect() as connection:
                # 没有就创建session记录
                connection.execute("BEGIN")
                connection.execute(
                    """
                    INSERT OR IGNORE INTO sessions (
                        user_id, session_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (user_id, session_id, now, now),
                )
                # 查询session和历史记录
                session_row = connection.execute(
                    """
                    SELECT summary, summary_through_sequence, version
                    FROM sessions
                    WHERE user_id = ? AND session_id = ?
                    """,
                    (user_id, session_id),
                ).fetchone()
                # 查询所有消息
                message_rows = connection.execute(
                    """
                    SELECT sequence, message_id, role, content, tool_name, created_at
                    FROM messages
                    WHERE user_id = ? AND session_id = ?
                    ORDER BY sequence ASC
                    """,
                    (user_id, session_id),
                ).fetchall()
        except sqlite3.Error as error:
            raise StorageError("could not load session") from error

        if session_row is None:
            raise StorageError("could not load session")
        try:
            # 将数据库中的每条消息转为message
            messages = [
                Message(
                    role=row["role"],
                    content=row["content"],
                    tool_name=row["tool_name"],
                    message_id=row["message_id"],
                    sequence=row["sequence"],
                    created_at=_parse_datetime(row["created_at"]),
                )
                for row in message_rows
            ]
            return Session(
                user_id=user_id,
                session_id=session_id,
                messages=messages,
                summary=session_row["summary"],
                summary_through_sequence=session_row[
                    "summary_through_sequence"
                ],
                version=session_row["version"],
            )
        except (TypeError, ValueError) as error:
            raise StorageError("stored session data is invalid") from error

    def save(self, session: Session) -> None:
        now = _utc_now_text()
        assigned_sequences: dict[str, int] = {}
        try:
            with self._connect() as connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute(
                    """
                    INSERT OR IGNORE INTO sessions (
                        user_id, session_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (session.user_id, session.session_id, now, now),
                )
                cursor = connection.execute(
                    """
                    UPDATE sessions
                    SET summary = ?,
                        summary_through_sequence = ?,
                        version = version + 1,
                        updated_at = ?
                    WHERE user_id = ? AND session_id = ? AND version = ?
                    """,
                    (
                        session.summary,
                        session.summary_through_sequence,
                        now,
                        session.user_id,
                        session.session_id,
                        session.version,
                    ),
                )
                if cursor.rowcount != 1:
                    raise ConcurrencyError("session changed before save")

                for message in session.messages:
                    if message.created_at.tzinfo is None:
                        raise StorageError(
                            "message created_at must include a timezone"
                        )
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO messages (
                            message_id, user_id, session_id, role, content,
                            tool_name, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            message.message_id,
                            session.user_id,
                            session.session_id,
                            message.role,
                            message.content,
                            message.tool_name,
                            message.created_at.astimezone(timezone.utc).isoformat(),
                        ),
                    )
                    row = connection.execute(
                        """
                        SELECT sequence, user_id, session_id, role, content, tool_name
                        FROM messages WHERE message_id = ?
                        """,
                        (message.message_id,),
                    ).fetchone()
                    if row is None or (
                        row["user_id"],
                        row["session_id"],
                        row["role"],
                        row["content"],
                        row["tool_name"],
                    ) != (
                        session.user_id,
                        session.session_id,
                        message.role,
                        message.content,
                        message.tool_name,
                    ):
                        raise StorageError("message_id refers to different data")
                    assigned_sequences[message.message_id] = row["sequence"]
        except ConcurrencyError:
            raise
        except StorageError:
            raise
        except sqlite3.Error as error:
            raise StorageError("could not save session") from error

        for message in session.messages:
            message.sequence = assigned_sequences[message.message_id]
        session.version += 1

    def add(
        self,
        user_id: str,
        session_id: str,
        content: str,
        idempotency_key: str,
    ) -> TodoItem:
        normalized = content.strip()
        if not normalized:
            raise StorageError("todo content must not be blank")
        if not idempotency_key:
            raise StorageError("todo idempotency key must not be blank")

        now = _utc_now_text()
        todo_id = uuid4().hex
        try:
            with self._connect() as connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute(
                    """
                    INSERT OR IGNORE INTO sessions (
                        user_id, session_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (user_id, session_id, now, now),
                )
                connection.execute(
                    """
                    INSERT OR IGNORE INTO todos (
                        todo_id, user_id, session_id, content, status,
                        idempotency_key, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, 'pending', ?, ?, ?)
                    """,
                    (
                        todo_id,
                        user_id,
                        session_id,
                        normalized,
                        idempotency_key,
                        now,
                        now,
                    ),
                )
                row = connection.execute(
                    """
                    SELECT todo_id, user_id, session_id, content, status,
                           created_at, updated_at
                    FROM todos
                    WHERE user_id = ? AND session_id = ? AND idempotency_key = ?
                    """,
                    (user_id, session_id, idempotency_key),
                ).fetchone()
                if row is None:
                    raise StorageError("could not save todo")
                if row["content"] != normalized:
                    raise StorageError(
                        "idempotency key was already used for different todo content"
                    )
        except StorageError:
            raise
        except sqlite3.Error as error:
            raise StorageError("could not save todo") from error
        return _todo_from_row(row)

    def list(self, user_id: str, session_id: str) -> list[TodoItem]:
        try:
            with self._connect() as connection:
                rows = connection.execute(
                    """
                    SELECT todo_id, user_id, session_id, content, status,
                           created_at, updated_at
                    FROM todos
                    WHERE user_id = ? AND session_id = ?
                    ORDER BY created_at ASC, todo_id ASC
                    """,
                    (user_id, session_id),
                ).fetchall()
        except sqlite3.Error as error:
            raise StorageError("could not list todos") from error
        try:
            return [_todo_from_row(row) for row in rows]
        except (TypeError, ValueError) as error:
            raise StorageError("stored todo data is invalid") from error

    def complete(
        self,
        user_id: str,
        session_id: str,
        todo_id: str,
    ) -> TodoItem:
        try:
            with self._connect() as connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute(
                    """
                    UPDATE todos
                    SET status = 'completed', updated_at = ?
                    WHERE todo_id = ? AND user_id = ? AND session_id = ?
                      AND status = 'pending'
                    """,
                    (_utc_now_text(), todo_id, user_id, session_id),
                )
                row = connection.execute(
                    """
                    SELECT todo_id, user_id, session_id, content, status,
                           created_at, updated_at
                    FROM todos
                    WHERE todo_id = ? AND user_id = ? AND session_id = ?
                    """,
                    (todo_id, user_id, session_id),
                ).fetchone()
                if row is None:
                    raise StorageError("todo was not found in this session")
        except StorageError:
            raise
        except sqlite3.Error as error:
            raise StorageError("could not complete todo") from error
        try:
            return _todo_from_row(row)
        except (TypeError, ValueError) as error:
            raise StorageError("stored todo data is invalid") from error

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version > _SCHEMA_VERSION:
                raise StorageError("SQLite schema version is not supported")
            if version == _SCHEMA_VERSION:
                return
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    summary TEXT NOT NULL DEFAULT '',
                    summary_through_sequence INTEGER NOT NULL DEFAULT 0,
                    version INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, session_id)
                );

                CREATE TABLE IF NOT EXISTS messages (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id TEXT NOT NULL UNIQUE,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'tool')),
                    content TEXT NOT NULL,
                    tool_name TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id, session_id)
                        REFERENCES sessions(user_id, session_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_session_sequence
                ON messages(user_id, session_id, sequence);

                CREATE TABLE IF NOT EXISTS todos (
                    todo_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    content TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('pending', 'completed')),
                    idempotency_key TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE (user_id, session_id, idempotency_key),
                    FOREIGN KEY (user_id, session_id)
                        REFERENCES sessions(user_id, session_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_todos_session_status
                ON todos(user_id, session_id, status, created_at);

                PRAGMA user_version = 1;
                """
            )


def _todo_from_row(row: sqlite3.Row) -> TodoItem:
    return TodoItem(
        todo_id=row["todo_id"],
        user_id=row["user_id"],
        session_id=row["session_id"],
        content=row["content"],
        status=row["status"],
        created_at=_parse_datetime(row["created_at"]),
        updated_at=_parse_datetime(row["updated_at"]),
    )


def _parse_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("stored timestamp has no timezone")
    return parsed


def _utc_now_text() -> str:
    return datetime.now(timezone.utc).isoformat()
