"""Create a consistent SQLite snapshot for the reservation portal."""

from __future__ import annotations

import argparse
import os

from app.backup import BackupError, backup_database


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea una copia consistente de SQLite.")
    parser.add_argument("--database", default=os.environ.get("DATABASE_PATH", "/data/reservas.sqlite3"))
    parser.add_argument("--output", required=True)
    arguments = parser.parse_args()
    try:
        backup_database(arguments.database, arguments.output)
    except BackupError as error:
        print(f"No se creó el respaldo: {error}")
        return 2
    print("Respaldo SQLite validado correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
