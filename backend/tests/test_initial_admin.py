import pytest
from werkzeug.security import check_password_hash

from app.admin import (
    InitialAdminAlreadyExists,
    InitialAdminError,
    create_initial_admin,
)
from app.db import apply_migrations, connect


def test_create_initial_admin_normalizes_email_and_hashes_password(tmp_path) -> None:
    database_path = tmp_path / "reservas.sqlite3"
    apply_migrations(str(database_path))

    admin_id = create_initial_admin(
        str(database_path), "  Admin@Example.com ", "una-clave-segura"
    )

    with connect(str(database_path)) as connection:
        administrator = connection.execute(
            "SELECT id, email, password_hash, role, active FROM users WHERE id = ?",
            (admin_id,),
        ).fetchone()

    assert administrator["email"] == "admin@example.com"
    assert administrator["role"] == "admin"
    assert administrator["active"] == 1
    assert administrator["password_hash"] != "una-clave-segura"
    assert check_password_hash(administrator["password_hash"], "una-clave-segura")


def test_create_initial_admin_refuses_a_second_administrator(tmp_path) -> None:
    database_path = tmp_path / "reservas.sqlite3"
    apply_migrations(str(database_path))
    create_initial_admin(str(database_path), "admin@example.com", "una-clave-segura")

    with pytest.raises(InitialAdminAlreadyExists):
        create_initial_admin(str(database_path), "otro@example.com", "otra-clave-segura")


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("correo-invalido", "una-clave-segura"),
        ("admin@example.com", "corta"),
    ],
)
def test_create_initial_admin_rejects_invalid_input(tmp_path, email, password) -> None:
    database_path = tmp_path / "reservas.sqlite3"
    apply_migrations(str(database_path))

    with pytest.raises(InitialAdminError):
        create_initial_admin(str(database_path), email, password)
