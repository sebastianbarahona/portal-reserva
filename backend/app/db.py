"""SQLite connection and migration utilities."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path


MIGRATIONS_DIRECTORY = Path(__file__).parent.parent / "migrations"


def connect(database_path: str, timeout: float = 3) -> sqlite3.Connection:
    """Open a SQLite connection with the required connection-level settings."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=timeout)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def apply_migrations(database_path: str) -> None:
    """Apply each SQL migration once and seed the fixed auditoriums idempotently."""
    with connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at INTEGER NOT NULL
            )
            """
        )
        applied_versions = {
            row["version"]
            for row in connection.execute("SELECT version FROM schema_migrations")
        }

        for migration_path in sorted(MIGRATIONS_DIRECTORY.glob("*.sql")):
            version = migration_path.stem
            if version in applied_versions:
                continue

            connection.executescript(migration_path.read_text(encoding="utf-8"))
            connection.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, int(time.time())),
            )


def database_is_available(database_path: str) -> bool:
    """Return whether a basic query can be completed against the configured DB."""
    try:
        with connect(database_path) as connection:
            connection.execute("SELECT 1").fetchone()
    except sqlite3.Error:
        return False
    return True
