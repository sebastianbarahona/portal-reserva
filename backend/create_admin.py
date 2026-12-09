"""Interactive entry point for the initial administrator account."""

from __future__ import annotations

import argparse
import getpass
import os
from pathlib import Path

from app.admin import InitialAdminError, create_initial_admin
from app.db import apply_migrations


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea el administrador inicial.")
    parser.add_argument(
        "--database",
        default=os.environ.get(
            "DATABASE_PATH", str(Path("data") / "reservas.sqlite3")
        ),
        help="Ruta de SQLite; por defecto usa DATABASE_PATH.",
    )
    arguments = parser.parse_args()

    email = input("Correo del administrador: ")
    password = getpass.getpass("Contraseña: ")
    confirmation = getpass.getpass("Confirmar contraseña: ")
    if password != confirmation:
        print("Las contraseñas no coinciden.")
        return 2

    apply_migrations(arguments.database)
    try:
        create_initial_admin(arguments.database, email, password)
    except InitialAdminError as error:
        print(f"No se creó el administrador: {error}")
        return 2

    print("Administrador inicial creado correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
