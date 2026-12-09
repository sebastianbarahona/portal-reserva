"""Restore a validated SQLite snapshot while the API is stopped."""

from __future__ import annotations

import argparse
import os

from app.backup import BackupError, restore_database


def main() -> int:
    parser = argparse.ArgumentParser(description="Restaura una copia validada de SQLite.")
    parser.add_argument("--database", default=os.environ.get("DATABASE_PATH", "/data/reservas.sqlite3"))
    parser.add_argument("--input", required=True)
    arguments = parser.parse_args()
    try:
        restore_database(arguments.database, arguments.input)
    except BackupError as error:
        print(f"No se restauró el respaldo: {error}")
        return 2
    print("Respaldo SQLite restaurado y validado correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
