from werkzeug.security import generate_password_hash
from app.admin import create_initial_admin
from app.db import connect

def _admin_client(app, database_path):
    create_initial_admin(str(database_path), "admin@example.com", "una-clave-segura")
    client = app.test_client()
    csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
    login = client.post("/api/auth/login", json={"email":"admin@example.com","password":"una-clave-segura"}, headers={"X-CSRF-Token":csrf})
    return client, login.get_json()["csrf_token"]

def test_admin_can_create_and_list_users(app, database_path):
    client, csrf = _admin_client(app, database_path)
    created = client.post("/api/admin/users", json={"email":"usuario@example.com","password":"otra-clave-segura"}, headers={"X-CSRF-Token":csrf})
    assert created.status_code == 201
    assert created.get_json()["user"]["role"] == "user"
    listed = client.get("/api/admin/users")
    assert listed.status_code == 200 and len(listed.get_json()["users"]) == 2

def test_non_admin_is_rejected(app, database_path):
    with connect(str(database_path)) as connection:
        connection.execute("INSERT INTO users (email,password_hash,role,active,created_at) VALUES ('u@example.com',?,'user',1,1)", (generate_password_hash("una-clave-segura", method="scrypt"),))
    client = app.test_client(); csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
    client.post("/api/auth/login", json={"email":"u@example.com","password":"una-clave-segura"}, headers={"X-CSRF-Token":csrf})
    assert client.get("/api/admin/users").status_code == 403

def test_last_admin_cannot_be_deactivated(app, database_path):
    client, csrf = _admin_client(app, database_path)
    response = client.patch("/api/admin/users/1", json={"active":False}, headers={"X-CSRF-Token":csrf})
    assert response.status_code == 409

def test_password_reset_invalidates_existing_sessions(app, database_path):
    client, csrf = _admin_client(app, database_path)
    response = client.patch("/api/admin/users/1", json={"password":"nueva-clave-segura"}, headers={"X-CSRF-Token":csrf})
    assert response.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_admin_deletes_only_user_without_history(app, database_path):
    client, csrf = _admin_client(app, database_path)
    created = client.post("/api/admin/users", json={"email":"temporal@example.com","password":"otra-clave-segura"}, headers={"X-CSRF-Token":csrf})
    user_id = created.get_json()["user"]["id"]
    assert client.delete(f"/api/admin/users/{user_id}", headers={"X-CSRF-Token":csrf}).status_code == 204
    assert all(user["id"] != user_id for user in client.get("/api/admin/users").get_json()["users"])


def test_admin_cannot_delete_user_with_reservation_or_self(app, database_path):
    client, csrf = _admin_client(app, database_path)
    created = client.post("/api/admin/users", json={"email":"con-historial@example.com","password":"otra-clave-segura"}, headers={"X-CSRF-Token":csrf})
    user_id = created.get_json()["user"]["id"]
    with connect(str(database_path)) as connection:
        connection.execute("INSERT INTO reservations (auditorium_id,user_id,starts_at,ends_at,purpose,status,created_at) VALUES (1,?,?,?,'Historial','active',1)", (user_id, 10, 20))
    assert client.delete(f"/api/admin/users/{user_id}", headers={"X-CSRF-Token":csrf}).status_code == 409
    assert client.delete("/api/admin/users/1", headers={"X-CSRF-Token":csrf}).status_code == 409

def test_admin_can_assign_role_but_cannot_demote_last_admin(app, database_path):
    client, csrf = _admin_client(app, database_path)
    created = client.post("/api/admin/users", json={"email":"otro@example.com","password":"otra-clave-segura"}, headers={"X-CSRF-Token":csrf})
    user_id = created.get_json()["user"]["id"]
    assert client.patch(f"/api/admin/users/{user_id}", json={"role":"admin"}, headers={"X-CSRF-Token":csrf}).status_code == 200
    assert client.patch("/api/admin/users/1", json={"role":"user"}, headers={"X-CSRF-Token":csrf}).status_code == 200
    second_admin = app.test_client()
    csrf = second_admin.get("/api/auth/csrf").get_json()["csrf_token"]
    login = second_admin.post("/api/auth/login", json={"email":"otro@example.com","password":"otra-clave-segura"}, headers={"X-CSRF-Token":csrf})
    assert second_admin.patch(f"/api/admin/users/{user_id}", json={"role":"user"}, headers={"X-CSRF-Token":login.get_json()["csrf_token"]}).status_code == 409

def test_login_is_rate_limited(app, database_path):
    create_initial_admin(str(database_path), "admin@example.com", "una-clave-segura")
    client = app.test_client()
    for _ in range(5):
        csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
        assert client.post("/api/auth/login", json={"email":"admin@example.com","password":"incorrecta"}, headers={"X-CSRF-Token":csrf}).status_code == 401
    csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
    assert client.post("/api/auth/login", json={"email":"admin@example.com","password":"incorrecta"}, headers={"X-CSRF-Token":csrf}).status_code == 429
