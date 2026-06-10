"""SQLite persistence for per-chat conversation memory.

Memory is hard-capped at MAX_HISTORY messages per chat: every insert
trims older rows, so the table never grows without bound.
"""

from __future__ import annotations

import os
import sqlite3

DEFAULT_DB_PATH = os.environ.get("ASSISTANT_DB_PATH", "assistant.db")
MAX_HISTORY = 20

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages (chat_id, id);
"""


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.executescript(_SCHEMA)
    return conn


def add_message(chat_id: int, role: str, content: str, db_path: str = DEFAULT_DB_PATH) -> None:
    """Store one message and trim the chat's history to MAX_HISTORY rows."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO messages (chat_id, role, content) VALUES (?, ?, ?)",
            (chat_id, role, content),
        )
        conn.execute(
            """
            DELETE FROM messages
            WHERE chat_id = ?
              AND id NOT IN (
                  SELECT id FROM messages
                  WHERE chat_id = ?
                  ORDER BY id DESC
                  LIMIT ?
              )
            """,
            (chat_id, chat_id, MAX_HISTORY),
        )


def get_history(chat_id: int, db_path: str = DEFAULT_DB_PATH) -> list[dict[str, str]]:
    """Return the chat's messages, oldest first, as API-ready dicts."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE chat_id = ? ORDER BY id",
            (chat_id,),
        ).fetchall()
    return [{"role": role, "content": content} for role, content in rows]


def clear_history(chat_id: int, db_path: str = DEFAULT_DB_PATH) -> int:
    """Delete the chat's memory. Returns the number of messages removed."""
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
    return cur.rowcount
