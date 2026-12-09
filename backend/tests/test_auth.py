import time
from app.admin import create_initial_admin
from app.db import connect

def _login(app, database_path):
    create_initial_admin(str(database_path), "admin@example.com", "una-clave-segura")
    client = app.test_client()
    csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
    response = client.post("/api/auth/login", json={"email":"admin@example.com", "password":"una-clave-segura"}, headers={"X-CSRF-Token":csrf})
    return client, response

def test_login_requires_csrf(app):
    response = app.test_client().post("/api/auth/login", json={"email":"a", "password":"b"})
    assert response.status_code == 403

def test_login_me_logout(app, database_path):
    client, login = _login(app, database_path)
    assert login.status_code == 200
    data = login.get_json()
    assert data["user"]["role"] == "admin"
    assert "HttpOnly" in login.headers["Set-Cookie"]
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/logout", headers={"X-CSRF-Token":data["csrf_token"]}).status_code == 204
    assert client.get("/api/auth/me").status_code == 401

def test_expired_session_is_rejected(app, database_path):
    client, _ = _login(app, database_path)
    with connect(str(database_path)) as connection:
        connection.execute("UPDATE sessions SET expires_at=?", (int(time.time()) - 1,))
    assert client.get("/api/auth/me").status_code == 401
