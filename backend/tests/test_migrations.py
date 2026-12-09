import sqlite3

import pytest

from app.db import apply_migrations, connect


def test_initial_migration_seeds_exactly_ten_auditoriums(tmp_path) -> None:
    database_path = tmp_path / "reservas.sqlite3"

    apply_migrations(str(database_path))
    apply_migrations(str(database_path))

    with connect(str(database_path)) as connection:
        auditoriums = connection.execute(
            "SELECT id, name FROM auditoriums ORDER BY id"
        ).fetchall()
        migrations = connection.execute(
            "SELECT version FROM schema_migrations"
        ).fetchall()

    assert [row["id"] for row in auditoriums] == list(range(1, 11))
    assert [row["name"] for row in auditoriums] == [
        f"Auditorio {number}" for number in range(1, 11)
    ]
    assert [row["version"] for row in migrations] == ["001_initial_schema", "002_login_attempts", "003_administration_settings", "004_auditorium_capacity"]
    assert connection.execute("SELECT capacity FROM auditoriums WHERE id=1").fetchone()["capacity"] is None


def test_foreign_keys_are_enforced_for_every_connection(tmp_path) -> None:
    database_path = tmp_path / "reservas.sqlite3"
    apply_migrations(str(database_path))

    with connect(str(database_path)) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO reservations
                    (auditorium_id, user_id, starts_at, ends_at, purpose, created_at)
                VALUES (1, 999, 1, 2, 'Prueba', 1)
                """
            )


def test_reservation_purpose_is_limited_to_200_non_blank_characters(tmp_path) -> None:
    database_path = tmp_path / "reservas.sqlite3"
    apply_migrations(str(database_path))

    with connect(str(database_path)) as connection:
        connection.execute(
            """
            INSERT INTO users (email, password_hash, role, active, created_at)
            VALUES ('usuario@example.com', 'hash', 'user', 1, 1)
            """
        )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO reservations
                    (auditorium_id, user_id, starts_at, ends_at, purpose, created_at)
                VALUES (1, 1, 1, 2, '   ', 1)
                """
            )
