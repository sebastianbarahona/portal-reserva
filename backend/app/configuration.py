"""Operational settings and auditorium administration helpers."""

from __future__ import annotations

import json
import time
from datetime import time as clock_time

from flask import Blueprint, current_app, jsonify, request

from app.auth import _error, _session, require_admin, require_csrf
from app.db import connect


configuration_blueprint = Blueprint("configuration", __name__, url_prefix="/api/admin")


def _parse_clock(value: str) -> clock_time:
    if not isinstance(value, str) or len(value) != 5 or value[2] != ":":
        raise ValueError("El horario debe usar formato HH:MM.")
    try:
        hour, minute = (int(part) for part in value.split(":"))
        parsed = clock_time(hour, minute)
    except ValueError as error:
        raise ValueError("El horario no es válido.") from error
    if minute not in (0, 30):
        raise ValueError("Los horarios deben coincidir con bloques de 30 minutos.")
    return parsed


def get_settings(connection) -> dict[str, str]:
    row = connection.execute(
        "SELECT opening_time,closing_time FROM app_settings WHERE id=1"
    ).fetchone()
    return {"opening_time": row["opening_time"], "closing_time": row["closing_time"]}


def validate_settings(data: dict) -> tuple[str, str]:
    if set(data) - {"opening_time", "closing_time"} or not data:
        raise ValueError("Indique opening_time y/o closing_time.")
    opening = data.get("opening_time")
    closing = data.get("closing_time")
    if opening is not None:
        _parse_clock(opening)
    if closing is not None:
        _parse_clock(closing)
    return opening, closing


def log_change(connection, action: str, target_type: str, target_id: str | None, detail: dict) -> None:
    connection.execute(
        "INSERT INTO audit_log (actor_user_id,action,target_type,target_id,detail,created_at) VALUES (?,?,?,?,?,?)",
        (_session()["user_id"], action, target_type, target_id, json.dumps(detail, sort_keys=True), int(time.time())),
    )


def _auditorium_payload(row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "active": bool(row["active"]),
        "capacity": row["capacity"],
    }


def _validate_capacity(value, *, required: bool) -> int | None:
    if value is None and not required:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 10000:
        raise ValueError("La capacidad debe ser un número entero entre 1 y 10.000.")
    return value


@configuration_blueprint.get("/settings")
@require_admin
def read_settings():
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        return jsonify(settings=get_settings(connection))


@configuration_blueprint.patch("/settings")
@require_admin
@require_csrf
def update_settings():
    data = request.get_json(silent=True) or {}
    try:
        requested_opening, requested_closing = validate_settings(data)
    except ValueError as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        current = get_settings(connection)
        opening = requested_opening or current["opening_time"]
        closing = requested_closing or current["closing_time"]
        if _parse_clock(opening) >= _parse_clock(closing):
            return _error(400, "VALIDATION_ERROR", "La hora inicial debe ser menor que la hora final.")
        future = connection.execute(
            "SELECT starts_at,ends_at FROM reservations WHERE status='active' AND ends_at>?",
            (int(time.time()),),
        ).fetchall()
        from app.reservations import SANTIAGO
        from datetime import datetime
        if any(
            datetime.fromtimestamp(row["starts_at"], SANTIAGO).time() < _parse_clock(opening)
            or datetime.fromtimestamp(row["ends_at"], SANTIAGO).time() > _parse_clock(closing)
            for row in future
        ):
            return _error(409, "SETTINGS_CONFLICT", "Existen reservas futuras fuera del horario propuesto.")
        connection.execute(
            "UPDATE app_settings SET opening_time=?,closing_time=?,updated_at=?,updated_by=? WHERE id=1",
            (opening, closing, int(time.time()), _session()["user_id"]),
        )
        log_change(connection, "update_settings", "settings", "1", {"opening_time": opening, "closing_time": closing})
    return jsonify(settings={"opening_time": opening, "closing_time": closing})


@configuration_blueprint.get("/auditoriums")
@require_admin
def list_auditoriums():
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        rows = connection.execute("SELECT id,name,active,capacity FROM auditoriums ORDER BY id").fetchall()
    return jsonify(auditoriums=[_auditorium_payload(row) for row in rows])


@configuration_blueprint.post("/auditoriums")
@require_admin
@require_csrf
def create_auditorium():
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
        return _error(400, "VALIDATION_ERROR", "El nombre debe tener entre 1 y 80 caracteres.")
    try:
        capacity = _validate_capacity(data.get("capacity"), required=True)
    except ValueError as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        try:
            cursor = connection.execute("INSERT INTO auditoriums (name,active,capacity) VALUES (?,1,?)", (name.strip(), capacity))
        except Exception as error:
            if "UNIQUE" in str(error).upper():
                return _error(409, "AUDITORIUM_EXISTS", "Ya existe un auditorio con ese nombre.")
            raise
        row = connection.execute("SELECT id,name,active,capacity FROM auditoriums WHERE id=?", (cursor.lastrowid,)).fetchone()
        log_change(connection, "create_auditorium", "auditorium", str(row["id"]), _auditorium_payload(row))
    return jsonify(auditorium=_auditorium_payload(row)), 201


@configuration_blueprint.patch("/auditoriums/<int:auditorium_id>")
@require_admin
@require_csrf
def update_auditorium(auditorium_id: int):
    data = request.get_json(silent=True) or {}
    if not data or set(data) - {"name", "active", "capacity"}:
        return _error(400, "VALIDATION_ERROR", "Indique name, active y/o capacity.")
    if "name" in data and (not isinstance(data["name"], str) or not 1 <= len(data["name"].strip()) <= 80):
        return _error(400, "VALIDATION_ERROR", "El nombre debe tener entre 1 y 80 caracteres.")
    if "active" in data and not isinstance(data["active"], bool):
        return _error(400, "VALIDATION_ERROR", "active debe ser booleano.")
    try:
        if "capacity" in data:
            _validate_capacity(data["capacity"], required=True)
    except ValueError as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        row = connection.execute("SELECT id,name,active,capacity FROM auditoriums WHERE id=?", (auditorium_id,)).fetchone()
        if row is None:
            return _error(404, "AUDITORIUM_NOT_FOUND", "El auditorio no existe.")
        if data.get("active") is False:
            future = connection.execute("SELECT 1 FROM reservations WHERE auditorium_id=? AND status='active' AND ends_at>?", (auditorium_id, int(time.time()))).fetchone()
            if future:
                return _error(409, "AUDITORIUM_IN_USE", "No puede desactivar un auditorio con reservas futuras activas.")
        try:
            if "name" in data:
                connection.execute("UPDATE auditoriums SET name=? WHERE id=?", (data["name"].strip(), auditorium_id))
            if "active" in data:
                connection.execute("UPDATE auditoriums SET active=? WHERE id=?", (int(data["active"]), auditorium_id))
            if "capacity" in data:
                connection.execute("UPDATE auditoriums SET capacity=? WHERE id=?", (data["capacity"], auditorium_id))
        except Exception as error:
            if "UNIQUE" in str(error).upper():
                return _error(409, "AUDITORIUM_EXISTS", "Ya existe un auditorio con ese nombre.")
            raise
        row = connection.execute("SELECT id,name,active,capacity FROM auditoriums WHERE id=?", (auditorium_id,)).fetchone()
        log_change(connection, "update_auditorium", "auditorium", str(auditorium_id), _auditorium_payload(row))
    return jsonify(auditorium=_auditorium_payload(row))
