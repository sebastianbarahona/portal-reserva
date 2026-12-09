"""Initial administrator creation, kept separate from HTTP authentication."""

from __future__ import annotations

import re
import sqlite3
import time

from werkzeug.security import generate_password_hash

from app.db import connect


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
MINIMUM_PASSWORD_LENGTH = 12


class InitialAdminError(ValueError):
    """Base error for invalid initial-administrator input."""


class InitialAdminAlreadyExists(InitialAdminError):
    """Raised when an administrator account already exists."""


def normalize_email(email: str) -> str:
    """Return a normalized, minimally validated email address."""
    normalized = email.strip().casefold()
    if not EMAIL_PATTERN.fullmatch(normalized) or len(normalized) > 254:
        raise InitialAdminError("El correo no tiene un formato válido.")
    return normalized


def validate_password(password: str) -> None:
    """Apply the minimum password policy without persisting the plaintext value."""
    if len(password) < MINIMUM_PASSWORD_LENGTH:
        raise InitialAdminError(
            f"La contraseña debe tener al menos {MINIMUM_PASSWORD_LENGTH} caracteres."
        )


def create_initial_admin(database_path: str, email: str, password: str) -> int:
    """Create the first administrator atomically and return its database ID."""
    normalized_email = normalize_email(email)
    validate_password(password)
    password_hash = generate_password_hash(password, method="scrypt")

    with connect(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing_admin = connection.execute(
            "SELECT 1 FROM users WHERE role = 'admin' LIMIT 1"
        ).fetchone()
        if existing_admin:
            raise InitialAdminAlreadyExists(
                "Ya existe un administrador; use la gestión de cuentas."
            )

        try:
            cursor = connection.execute(
                """
                INSERT INTO users (email, password_hash, role, active, created_at)
                VALUES (?, ?, 'admin', 1, ?)
                """,
                (normalized_email, password_hash, int(time.time())),
            )
        except sqlite3.IntegrityError as error:
            raise InitialAdminError("No fue posible crear el administrador.") from error

    return int(cursor.lastrowid)
