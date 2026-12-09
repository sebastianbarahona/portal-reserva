from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.admin import create_initial_admin


def _admin_client(app, database_path):
    create_initial_admin(str(database_path), "admin@example.com", "una-clave-segura")
    client = app.test_client()
    csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
    login = client.post("/api/auth/login", json={"email":"admin@example.com", "password":"una-clave-segura"}, headers={"X-CSRF-Token": csrf})
    return client, login.get_json()["csrf_token"]


def test_administrator_manages_settings_and_auditoriums(app, database_path):
    client, csrf = _admin_client(app, database_path)
    assert client.get("/api/settings").get_json()["settings"] == {"opening_time": "08:00", "closing_time": "22:00"}
    changed = client.patch("/api/admin/settings", json={"opening_time":"09:00", "closing_time":"21:00"}, headers={"X-CSRF-Token":csrf})
    assert changed.status_code == 200 and changed.get_json()["settings"]["opening_time"] == "09:00"
    added = client.post("/api/admin/auditoriums", json={"name":"Auditorio 11", "capacity":120}, headers={"X-CSRF-Token":csrf})
    assert added.status_code == 201
    room_id = added.get_json()["auditorium"]["id"]
    assert added.get_json()["auditorium"]["capacity"] == 120
    changed_capacity = client.patch(f"/api/admin/auditoriums/{room_id}", json={"capacity":180}, headers={"X-CSRF-Token":csrf})
    assert changed_capacity.status_code == 200 and changed_capacity.get_json()["auditorium"]["capacity"] == 180
    assert client.patch(f"/api/admin/auditoriums/{room_id}", json={"active":False}, headers={"X-CSRF-Token":csrf}).status_code == 200


def test_auditorium_capacity_must_be_a_positive_integer(app, database_path):
    client, csrf = _admin_client(app, database_path)
    response = client.post("/api/admin/auditoriums", json={"name":"Sin capacidad"}, headers={"X-CSRF-Token":csrf})
    assert response.status_code == 400
    response = client.patch("/api/admin/auditoriums/1", json={"capacity":0}, headers={"X-CSRF-Token":csrf})
    assert response.status_code == 400


def test_settings_rejects_future_reservation_outside_proposed_hours(app, database_path):
    client, csrf = _admin_client(app, database_path)
    zone = ZoneInfo("America/Santiago")
    start = (datetime.now(zone) + timedelta(days=2)).replace(hour=10, minute=0, second=0, microsecond=0)
    reservation = client.post("/api/reservations", json={"auditorium_id":1, "starts_at":start.isoformat(), "ends_at":(start + timedelta(minutes=30)).isoformat(), "purpose":"Prueba"}, headers={"X-CSRF-Token":csrf})
    assert reservation.status_code == 201
    response = client.patch("/api/admin/settings", json={"opening_time":"11:00", "closing_time":"21:00"}, headers={"X-CSRF-Token":csrf})
    assert response.status_code == 409
