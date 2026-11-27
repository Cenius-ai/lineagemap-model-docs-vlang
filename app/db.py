"""SQLite access layer: one short-lived connection per unit of work.

Foreign keys are enforced on every connection (SQLite disables them by
default), and WAL keeps a reader from blocking the writer.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import config

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


@contextmanager
def get_conn():
    """Yield a connection inside a transaction, commit on success, roll back on error."""
    conn = sqlite3.connect(config.DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_model_columns(conn) -> None:
    """Add columns introduced after a database was first created."""
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(models)")}
    if "materialization" not in existing:
        conn.execute(
            "ALTER TABLE models ADD COLUMN materialization TEXT NOT NULL DEFAULT 'view'"
        )


def init_db():
    """Create every table and index if it is missing. Safe to call on every boot."""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_conn() as conn:
        conn.executescript(schema)
        _ensure_model_columns(conn)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
