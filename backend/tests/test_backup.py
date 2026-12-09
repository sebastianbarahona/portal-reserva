from app.admin import create_initial_admin
from app.backup import BackupError, backup_database, restore_database
from app.db import apply_migrations, connect


def test_backup_and_restore_preserve_a_valid_snapshot(tmp_path):
    database = tmp_path / "reservas.sqlite3"
    snapshot = tmp_path / "respaldo.sqlite3"
    apply_migrations(str(database))
    create_initial_admin(str(database), "admin@example.com", "una-clave-segura")

    backup_database(str(database), str(snapshot))
    with connect(str(database)) as connection:
        connection.execute("DELETE FROM users")

    restore_database(str(database), str(snapshot))
    with connect(str(database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_restore_rejects_an_invalid_snapshot(tmp_path):
    database = tmp_path / "reservas.sqlite3"
    invalid_snapshot = tmp_path / "invalido.sqlite3"
    invalid_snapshot.write_text("no es sqlite", encoding="utf-8")

    try:
        restore_database(str(database), str(invalid_snapshot))
    except BackupError:
        pass
    else:
        raise AssertionError("Se esperaba rechazar una copia inválida")
