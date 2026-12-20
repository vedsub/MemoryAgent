"""SQLite-backed long-term memory service for Google ADK."""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import re
import sqlite3
from typing import Iterator

from google.adk.memory.base_memory_service import (
    BaseMemoryService,
    SearchMemoryResponse,
)
from google.adk.memory.memory_entry import MemoryEntry
from google.genai import types

_SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_name TEXT NOT NULL,
    user_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    author TEXT NOT NULL,
    text TEXT NOT NULL,
    ts REAL NOT NULL,
    UNIQUE (app_name, user_id, session_id, event_id)
);
"""


def _extract_text(event) -> str:
    """Return concatenated text parts from an event."""
    content = getattr(event, "content", None)
    if content is None:
        return ""
    parts = getattr(content, "parts", None) or []
    return "".join(
        text for part in parts if isinstance((text := getattr(part, "text", None)), str)
    ).strip()


class SqliteMemoryService(BaseMemoryService):
    """Persistent local memory service backed by a SQLite database."""

    def __init__(self, db_path: str | Path = "memories.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(_SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _insert(
        self,
        conn: sqlite3.Connection,
        *,
        app_name: str,
        user_id: str,
        session_id: str,
        event,
    ) -> None:
        text = _extract_text(event)
        if not text:
            return
        event_id = str(getattr(event, "id", None) or "")
        author = str(getattr(event, "author", None) or "")
        ts = getattr(event, "timestamp", None)
        if ts is None:
            ts = datetime.now(timezone.utc).timestamp()
        conn.execute(
            """
            INSERT OR IGNORE INTO memories
                (app_name, user_id, session_id, event_id, author, text, ts)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (app_name, user_id, session_id, event_id, author, text, float(ts)),
        )

    async def add_session_to_memory(self, session) -> None:
        with self._conn() as conn:
            for event in getattr(session, "events", None) or []:
                self._insert(
                    conn,
                    app_name=session.app_name,
                    user_id=session.user_id,
                    session_id=session.id,
                    event=event,
                )

    async def add_events_to_memory(
        self,
        *,
        app_name: str,
        user_id: str,
        events,
        session_id: str | None = None,
        custom_metadata=None,
    ) -> None:
        sid = session_id or ""
        with self._conn() as conn:
            for event in events:
                self._insert(
                    conn,
                    app_name=app_name,
                    user_id=user_id,
                    session_id=sid,
                    event=event,
                )

    async def search_memory(
        self,
        *,
        app_name: str,
        user_id: str,
        query: str,
    ) -> SearchMemoryResponse:
        words = [w.lower() for w in re.findall(r"\w+", query or "") if len(w) > 2]
        if not words:
            return SearchMemoryResponse(memories=[])

        like_clauses = " OR ".join("lower(text) LIKE ?" for _ in words)
        params = [app_name, user_id, *(f"%{w}%" for w in words)]
        sql = f"""
            SELECT author, text, ts
            FROM memories
            WHERE app_name = ? AND user_id = ? AND ({like_clauses})
            ORDER BY ts DESC
            LIMIT 5
        """
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()

        memories = [
            MemoryEntry(
                content=types.Content(
                    role="user" if row["author"] == "user" else "model",
                    parts=[types.Part(text=row["text"])],
                ),
                author=row["author"],
                timestamp=datetime.fromtimestamp(
                    row["ts"], tz=timezone.utc
                ).isoformat(),
            )
            for row in rows
        ]
        return SearchMemoryResponse(memories=memories)
