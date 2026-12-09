import pytest
from app import create_app

@pytest.fixture
def database_path(tmp_path):
    return tmp_path / "reservas.sqlite3"

@pytest.fixture
def app(database_path):
    return create_app({"TESTING": True, "DATABASE_PATH": str(database_path)})
