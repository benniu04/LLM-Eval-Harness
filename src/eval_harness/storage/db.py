"""SQLite connection management and schema initialisation."""

from __future__ import annotations

import sqlite3
from importlib import resources
from pathlib import Path

# Bump this when schema.sql changes. The schema-roundtrip test guards migrations.
SCHEMA_VERSION = 1


def _schema_sql() -> str:
    """Return the bundled DDL script shipped alongside this module."""
    return resources.files("eval_harness.storage").joinpath("schema.sql").read_text()


def get_connection(db_path: Path | str) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys on and row access by name."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | str) -> Path:
    """Create (or migrate) the harness database at ``db_path``.

    Idempotent: every ``CREATE`` uses ``IF NOT EXISTS``. Creates parent
    directories as needed and stamps ``PRAGMA user_version``. Returns the path.
    """
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        conn.executescript(_schema_sql())
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()
    finally:
        conn.close()
    return db_path


def schema_version(db_path: Path | str) -> int:
    """Return the ``PRAGMA user_version`` recorded in the database."""
    conn = get_connection(db_path)
    try:
        return int(conn.execute("PRAGMA user_version").fetchone()[0])
    finally:
        conn.close()
