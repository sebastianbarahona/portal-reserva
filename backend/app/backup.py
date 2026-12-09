"""Consistent SQLite backup and restore helpers."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path


class BackupError(RuntimeError):
    """Raised when a database backup cannot safely be used."""


def _integrity_check(database_path: Path) -> None:
    try:
        with sqlite3.connect(database_path) as connection:
            result = connection.execute("PRAGMA integrity_check").fetchone()[0]
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
    except sqlite3.Error as error:
        raise BackupError("La copia SQLite no se puede abrir.") from error

    if result != "ok" or not {"users", "auditoriums", "reservations"}.issubset(tables):
        raise BackupError("La copia SQLite no supera la validación de integridad.")


def backup_database(database_path: str, output_path: str) -> None:
    """Create a consistent SQLite snapshot without stopping its readers."""
    source = Path(database_path)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        with sqlite3.connect(source) as source_connection:
            with sqlite3.connect(output) as destination_connection:
                source_connection.backup(destination_connection)
    except sqlite3.Error as error:
        raise BackupError("No se pudo crear la copia SQLite.") from error

    _integrity_check(output)
    try:
        os.chmod(output, 0o600)
    except OSError:
        pass


def restore_database(database_path: str, backup_path: str) -> None:
    """Validate a snapshot and atomically replace the destination database."""
    destination = Path(database_path)
    source = Path(backup_path)
    temporary = destination.with_suffix(destination.suffix + ".restoring")
    _integrity_check(source)

    try:
        with sqlite3.connect(source) as source_connection:
            with sqlite3.connect(temporary) as destination_connection:
                source_connection.backup(destination_connection)
        _integrity_check(temporary)
        os.replace(temporary, destination)
        os.chmod(destination, 0o600)
    except (sqlite3.Error, OSError) as error:
        temporary.unlink(missing_ok=True)
        raise BackupError("No se pudo restaurar la copia SQLite.") from error
