from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone, time as clock_time
from threading import Barrier
import time
from zoneinfo import ZoneInfo
from app.admin import create_initial_admin
from app.db import connect
import app.reservations as reservations_module
from werkzeug.security import generate_password_hash

def _client(app, database_path):
    create_initial_admin(str(database_path), "admin@example.com", "una-clave-segura")
    client = app.test_client(); csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
    login = client.post("/api/auth/login", json={"email":"admin@example.com","password":"una-clave-segura"}, headers={"X-CSRF-Token":csrf})
    return client, login.get_json()["csrf_token"]

def _times():
    start = (datetime.now(ZoneInfo("America/Santiago")) + timedelta(days=2)).replace(hour=10, minute=0, second=0, microsecond=0)
    return start, start + timedelta(minutes=30)

def test_create_conflict_adjacent_and_availability(app, database_path):
    client, csrf = _client(app, database_path); start, end = _times()
    payload = {"auditorium_id":1,"starts_at":start.isoformat(),"ends_at":end.isoformat(),"purpose":"Reunión"}
    assert client.post("/api/reservations", json=payload, headers={"X-CSRF-Token":csrf}).status_code == 201
    assert client.post("/api/reservations", json=payload, headers={"X-CSRF-Token":csrf}).status_code == 409
    adjacent = dict(payload, starts_at=end.isoformat(), ends_at=(end+timedelta(minutes=30)).isoformat())
    assert client.post("/api/reservations", json=adjacent, headers={"X-CSRF-Token":csrf}).status_code == 201
    response = client.get(f"/api/availability?from={start.isoformat()}&to={(end+timedelta(minutes=30)).isoformat()}&auditorium_id=1")
    assert response.status_code == 200 and len(response.get_json()["blocks"]) == 2


def test_reservations_accept_all_configured_durations(app, database_path):
    client, csrf = _client(app, database_path); start, _ = _times()
    for auditorium_id, duration in enumerate((30, 60, 90, 120), start=1):
        response = client.post("/api/reservations", json={"auditorium_id":auditorium_id, "starts_at":start.isoformat(), "ends_at":(start + timedelta(minutes=duration)).isoformat(), "purpose":"Duración válida"}, headers={"X-CSRF-Token":csrf})
        assert response.status_code == 201

def test_auditoriums_expose_capacity_without_reservation_details(app, database_path):
    client, _ = _client(app, database_path)
    response = client.get("/api/auditoriums")
    assert response.status_code == 200
    assert len(response.get_json()["auditoriums"]) == 10
    assert set(response.get_json()["auditoriums"][0]) == {"id", "name", "capacity"}
    assert response.get_json()["auditoriums"][0]["capacity"] is None


def test_global_availability_and_history_classification_are_admin_controlled(app, database_path):
    client, csrf = _client(app, database_path)
    zone = ZoneInfo("America/Santiago")
    past_start = (datetime.now(zone) - timedelta(hours=2)).replace(minute=0, second=0, microsecond=0)
    now = int(time.time())
    with connect(str(database_path)) as connection:
        connection.execute("INSERT INTO reservations (auditorium_id,user_id,starts_at,ends_at,purpose,status,created_at) VALUES (1,1,?,?,?,'active',?)", (int(past_start.timestamp()), now - 1800, "Realizada", now - 7200))
    future_start, future_end = _times()
    client.post("/api/reservations", json={"auditorium_id":1, "starts_at":future_start.isoformat(), "ends_at":future_end.isoformat(), "purpose":"Futura"}, headers={"X-CSRF-Token":csrf})
    history = client.get(f"/api/reservations?from={(past_start-timedelta(days=1)).isoformat()}&to={(future_end+timedelta(days=1)).isoformat()}&phase=history")
    assert history.status_code == 200 and [item["purpose"] for item in history.get_json()["reservations"]] == ["Realizada"]
    global_availability = client.get(f"/api/availability?from={future_start.isoformat()}&to={future_end.isoformat()}")
    assert global_availability.status_code == 200

def test_own_history_and_cancellation_release_the_interval(app, database_path):
    client, csrf = _client(app, database_path); start, end = _times()
    created = client.post("/api/reservations", json={"auditorium_id":2,"starts_at":start.isoformat(),"ends_at":end.isoformat(),"purpose":"Prueba"}, headers={"X-CSRF-Token":csrf})
    reservation_id = created.get_json()["reservation"]["id"]
    cancelled = client.post(f"/api/reservations/{reservation_id}/cancel", json={}, headers={"X-CSRF-Token":csrf})
    assert cancelled.status_code == 200 and cancelled.get_json()["reservation"]["status"] == "cancelled"
    repeated = client.post(f"/api/reservations/{reservation_id}/cancel", json={}, headers={"X-CSRF-Token":csrf})
    assert repeated.status_code == 200 and repeated.get_json()["reservation"]["status"] == "cancelled"
    listed = client.get(f"/api/reservations?from={start.isoformat()}&to={end.isoformat()}&page=1")
    assert listed.status_code == 200 and listed.get_json()["reservations"][0]["status"] == "cancelled"
    available = client.get(f"/api/availability?from={start.isoformat()}&to={end.isoformat()}&auditorium_id=2")
    assert available.get_json()["blocks"] == []

def test_invalid_and_past_intervals_are_rejected(app, database_path):
    client, csrf = _client(app, database_path); start, end = _times()
    cases = [
        (start - timedelta(days=3), start - timedelta(days=3, minutes=-30)),
        (start.replace(minute=15), start.replace(minute=45)),
        (start, start + timedelta(minutes=150)),
        (start.replace(hour=21, minute=30), (start + timedelta(days=1)).replace(hour=8, minute=0)),
    ]
    for invalid_start, invalid_end in cases:
        response = client.post("/api/reservations", json={"auditorium_id":3,"starts_at":invalid_start.isoformat(),"ends_at":invalid_end.isoformat(),"purpose":"Prueba"}, headers={"X-CSRF-Token":csrf})
        assert response.status_code == 400

def test_offset_must_match_santiago_and_valid_zone_offset_is_accepted(app, database_path):
    client, csrf = _client(app, database_path); start, end = _times()
    wrong_offset = timezone(start.utcoffset() + timedelta(hours=1))
    invalid = client.post("/api/reservations", json={"auditorium_id":4,"starts_at":start.replace(tzinfo=wrong_offset).isoformat(),"ends_at":end.replace(tzinfo=wrong_offset).isoformat(),"purpose":"Prueba"}, headers={"X-CSRF-Token":csrf})
    assert invalid.status_code == 400
    valid = client.post("/api/reservations", json={"auditorium_id":4,"starts_at":start.isoformat(),"ends_at":end.isoformat(),"purpose":"Prueba"}, headers={"X-CSRF-Token":csrf})
    assert valid.status_code == 201

def test_reservation_works_on_next_santiago_offset_change_date(app, database_path):
    client, csrf = _client(app, database_path)
    zone = ZoneInfo("America/Santiago")
    today = datetime.now(zone).date()
    previous_offset = datetime.combine(today, clock_time(12), zone).utcoffset()
    transition_day = next(
        day for day in (today + timedelta(days=offset) for offset in range(1, 731))
        if datetime.combine(day, clock_time(12), zone).utcoffset() != previous_offset
    )
    start = datetime.combine(transition_day, clock_time(10), zone)
    response = client.post("/api/reservations", json={"auditorium_id":6,"starts_at":start.isoformat(),"ends_at":(start+timedelta(minutes=30)).isoformat(),"purpose":"Cambio horario"}, headers={"X-CSRF-Token":csrf})
    assert response.status_code == 201

def test_started_reservation_cannot_be_cancelled(app, database_path):
    client, csrf = _client(app, database_path)
    now = int(datetime.now(timezone.utc).timestamp())
    with connect(str(database_path)) as connection:
        cursor = connection.execute("INSERT INTO reservations (auditorium_id,user_id,starts_at,ends_at,purpose,status,created_at) VALUES (5,1,?,?,?,'active',?)", (now-3600, now-1800, "Pasada", now-7200))
    response = client.post(f"/api/reservations/{cursor.lastrowid}/cancel", json={}, headers={"X-CSRF-Token":csrf})
    assert response.status_code == 400

def test_simultaneous_overlap_creates_only_one_reservation(app, database_path):
    create_initial_admin(str(database_path), "admin@example.com", "una-clave-segura")
    start, end = _times(); barrier = Barrier(2)
    def reserve():
        client = app.test_client(); csrf = client.get("/api/auth/csrf").get_json()["csrf_token"]
        login = client.post("/api/auth/login", json={"email":"admin@example.com","password":"una-clave-segura"}, headers={"X-CSRF-Token":csrf})
        barrier.wait()
        return client.post("/api/reservations", json={"auditorium_id":7,"starts_at":start.isoformat(),"ends_at":end.isoformat(),"purpose":"Simultánea"}, headers={"X-CSRF-Token":login.get_json()["csrf_token"]}).status_code
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: reserve(), range(2)))
    assert sorted(results) == [201, 409]
    with connect(str(database_path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM reservations WHERE auditorium_id=7").fetchone()[0] == 1

def test_administrator_lists_all_and_cancels_other_user_with_reason(app, database_path):
    admin, admin_csrf = _client(app, database_path)
    with connect(str(database_path)) as connection:
        connection.execute("INSERT INTO users (email,password_hash,role,active,created_at) VALUES ('user@example.com',?,'user',1,1)", (generate_password_hash("una-clave-segura", method="scrypt"),))
    user = app.test_client(); csrf = user.get("/api/auth/csrf").get_json()["csrf_token"]
    login = user.post("/api/auth/login", json={"email":"user@example.com","password":"una-clave-segura"}, headers={"X-CSRF-Token":csrf})
    start, end = _times()
    created = user.post("/api/reservations", json={"auditorium_id":8,"starts_at":start.isoformat(),"ends_at":end.isoformat(),"purpose":"Ajena"}, headers={"X-CSRF-Token":login.get_json()["csrf_token"]})
    reservation_id = created.get_json()["reservation"]["id"]
    listed = admin.get(f"/api/reservations?scope=all&from={start.isoformat()}&to={end.isoformat()}")
    assert listed.status_code == 200 and len(listed.get_json()["reservations"]) == 1
    assert admin.post(f"/api/reservations/{reservation_id}/cancel", json={}, headers={"X-CSRF-Token":admin_csrf}).status_code == 400
    cancelled = admin.post(f"/api/reservations/{reservation_id}/cancel", json={"reason":"Mantención"}, headers={"X-CSRF-Token":admin_csrf})
    assert cancelled.status_code == 200 and cancelled.get_json()["reservation"]["status"] == "cancelled"

def test_database_lock_returns_recoverable_503(app, database_path, monkeypatch):
    client, csrf = _client(app, database_path); start, end = _times()
    original_connect = reservations_module.connect
    monkeypatch.setattr(reservations_module, "connect", lambda path: original_connect(path, timeout=0))
    lock = connect(str(database_path), timeout=0)
    lock.execute("BEGIN IMMEDIATE")
    try:
        response = client.post("/api/reservations", json={"auditorium_id":9,"starts_at":start.isoformat(),"ends_at":end.isoformat(),"purpose":"Bloqueada"}, headers={"X-CSRF-Token":csrf})
    finally:
        lock.rollback(); lock.close()
    assert response.status_code == 503
    with connect(str(database_path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM reservations WHERE auditorium_id=9").fetchone()[0] == 0
