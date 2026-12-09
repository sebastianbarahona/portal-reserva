from app import create_app


def test_health_returns_ok(tmp_path) -> None:
    app = create_app({"DATABASE_PATH": str(tmp_path / "reservas.sqlite3")})
    response = app.test_client().get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
