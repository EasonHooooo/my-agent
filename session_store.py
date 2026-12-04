import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / ".data" / "sessions.db"


@contextmanager
def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize():
    with _connect() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)


def list_sessions():
    with _connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT id, title, updated_at FROM sessions ORDER BY updated_at DESC"
        )]


def create_session(title="新会话"):
    session_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as db:
        db.execute(
            "INSERT INTO sessions (id, title, updated_at) VALUES (?, ?, ?)",
            (session_id, title, now),
        )
    return session_id


def get_messages(session_id):
    with _connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id",
            (session_id,),
        )]


def add_message(session_id, role, content):
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as db:
        db.execute(
            "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, now),
        )
        db.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))


def rename_session(session_id, title):
    with _connect() as db:
        db.execute(
            "UPDATE sessions SET title = ? WHERE id = ?",
            (title.strip() or "新会话", session_id),
        )


def delete_session(session_id):
    with _connect() as db:
        db.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
