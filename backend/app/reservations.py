"""Availability and transactional reservation creation."""
from __future__ import annotations
import sqlite3
import time
from datetime import datetime, time as clock_time
from zoneinfo import ZoneInfo
from flask import Blueprint, current_app, jsonify, request
from app.auth import _error, _session, require_csrf, require_session
from app.configuration import get_settings
from app.db import connect

reservations_blueprint = Blueprint("reservations", __name__, url_prefix="/api")
SANTIAGO = ZoneInfo("America/Santiago")

@reservations_blueprint.get("/auditoriums")
@require_session
def auditoriums():
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        rows = connection.execute("SELECT id,name,capacity FROM auditoriums WHERE active=1 ORDER BY id").fetchall()
    return jsonify(auditoriums=[dict(row) for row in rows])

def _parse(value):
    if not isinstance(value, str):
        raise ValueError("La fecha debe usar RFC 3339 con offset.")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("La fecha debe incluir offset.")
    local = parsed.astimezone(SANTIAGO)
    if parsed.utcoffset() != local.utcoffset():
        raise ValueError("El offset no corresponde a America/Santiago.")
    return int(parsed.timestamp()), local

def _valid_interval(starts, ends, settings):
    if ends <= starts or starts <= datetime.now(SANTIAGO):
        raise ValueError("El intervalo debe ser futuro y tener fin posterior al inicio.")
    if starts.date() != ends.date():
        raise ValueError("La reserva no puede cruzar de día.")
    opening = clock_time(*map(int, settings["opening_time"].split(":")))
    closing = clock_time(*map(int, settings["closing_time"].split(":")))
    if starts.time() < opening or ends.time() > closing:
        raise ValueError(f"El horario debe estar entre {settings['opening_time']} y {settings['closing_time']}.")
    if any(value.minute not in (0, 30) or value.second or value.microsecond for value in (starts, ends)):
        raise ValueError("Los horarios deben coincidir con franjas de 30 minutos.")
    duration = int((ends - starts).total_seconds())
    if duration not in (1800, 3600, 5400, 7200):
        raise ValueError("La duración debe ser de 30, 60, 90 o 120 minutos.")

def _reservation_payload(row):
    return {"id":row["id"], "auditorium_id":row["auditorium_id"], "starts_at":row["starts_at"], "ends_at":row["ends_at"], "purpose":row["purpose"], "status":row["status"]}

def _owned_payload(row):
    result = _reservation_payload(row)
    result.update(cancelled_at=row["cancelled_at"], cancellation_reason=row["cancellation_reason"])
    return result

@reservations_blueprint.get("/settings")
@require_session
def public_settings():
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        return jsonify(settings=get_settings(connection))

@reservations_blueprint.get("/availability")
@require_session
def availability():
    try:
        starts_at, _ = _parse(request.args.get("from"))
        ends_at, _ = _parse(request.args.get("to"))
        if ends_at <= starts_at or ends_at - starts_at > 31 * 86400:
            raise ValueError("El intervalo debe ser positivo y de hasta 31 días.")
        auditorium_id = request.args.get("auditorium_id", type=int)
        if request.args.get("auditorium_id") is not None and auditorium_id is None:
            raise ValueError("El auditorio no existe.")
    except ValueError as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    sql = "SELECT auditorium_id,starts_at,ends_at FROM reservations WHERE status='active' AND starts_at < ? AND ends_at > ?"
    arguments = [ends_at, starts_at]
    if auditorium_id is not None:
        sql += " AND auditorium_id=?"; arguments.append(auditorium_id)
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        if auditorium_id is None and _session()["role"] != "admin":
            return _error(403, "SCOPE_FORBIDDEN", "Solo un administrador puede consultar la disponibilidad global.")
        if auditorium_id is not None and connection.execute("SELECT 1 FROM auditoriums WHERE id=? AND active=1", (auditorium_id,)).fetchone() is None:
            return _error(400, "VALIDATION_ERROR", "El auditorio no existe o está inactivo.")
        rows = connection.execute(sql + " ORDER BY starts_at", arguments).fetchall()
    return jsonify(blocks=[dict(row) for row in rows])

@reservations_blueprint.post("/reservations")
@require_session
@require_csrf
def create_reservation():
    data = request.get_json(silent=True) or {}
    try:
        auditorium_id = data["auditorium_id"]
        if not isinstance(auditorium_id, int):
            raise ValueError("El auditorio no existe.")
        purpose = data["purpose"]
        if not isinstance(purpose, str) or not 1 <= len(purpose.strip()) <= 200:
            raise ValueError("El motivo debe tener entre 1 y 200 caracteres.")
        starts_at, starts = _parse(data["starts_at"])
        ends_at, ends = _parse(data["ends_at"])
    except (KeyError, ValueError) as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    try:
        with connect(current_app.config["DATABASE_PATH"]) as connection:
            connection.execute("BEGIN IMMEDIATE")
            _valid_interval(starts, ends, get_settings(connection))
            if connection.execute("SELECT 1 FROM auditoriums WHERE id=? AND active=1", (auditorium_id,)).fetchone() is None:
                return _error(400, "VALIDATION_ERROR", "El auditorio no existe o está inactivo.")
            conflict = connection.execute("SELECT 1 FROM reservations WHERE auditorium_id=? AND status='active' AND starts_at < ? AND ends_at > ?", (auditorium_id, ends_at, starts_at)).fetchone()
            if conflict:
                return _error(409, "RESERVATION_CONFLICT", "El auditorio ya está reservado en ese horario.")
            cursor = connection.execute("INSERT INTO reservations (auditorium_id,user_id,starts_at,ends_at,purpose,status,created_at) VALUES (?,?,?,?,?,'active',?)", (auditorium_id, _session()["user_id"], starts_at, ends_at, purpose.strip(), int(time.time())))
            row = connection.execute("SELECT id,auditorium_id,starts_at,ends_at,purpose,status FROM reservations WHERE id=?", (cursor.lastrowid,)).fetchone()
    except ValueError as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    except sqlite3.OperationalError:
        return _error(503, "DATABASE_BUSY", "La reserva no pudo procesarse; reintente.")
    return jsonify(reservation=_reservation_payload(row)), 201

@reservations_blueprint.get("/reservations")
@require_session
def list_reservations():
    scope = request.args.get("scope", "mine")
    phase = request.args.get("phase")
    if scope not in ("mine", "all"):
        return _error(400, "VALIDATION_ERROR", "scope debe ser mine o all.")
    if scope == "all" and _session()["role"] != "admin":
        return _error(403, "SCOPE_FORBIDDEN", "Solo un administrador puede consultar todas las reservas.")
    if phase not in (None, "upcoming", "current", "history"):
        return _error(400, "VALIDATION_ERROR", "phase debe ser upcoming, current o history.")
    try:
        starts_at, _ = _parse(request.args.get("from"))
        ends_at, _ = _parse(request.args.get("to"))
        page = int(request.args.get("page", "1"))
        if ends_at <= starts_at or page < 1:
            raise ValueError("El rango o la página no son válidos.")
    except (TypeError, ValueError) as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    conditions, arguments = ["starts_at < ?", "ends_at > ?"], [ends_at, starts_at]
    if scope == "mine":
        conditions.append("user_id=?"); arguments.append(_session()["user_id"])
    now = int(time.time())
    if phase == "upcoming":
        conditions.extend(["status='active'", "starts_at > ?"]); arguments.append(now)
    elif phase == "current":
        conditions.extend(["status='active'", "starts_at <= ?", "ends_at > ?"]); arguments.extend([now, now])
    elif phase == "history":
        conditions.append("(status='cancelled' OR ends_at <= ?)"); arguments.append(now)
    arguments.extend([50, (page - 1) * 50])
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        rows = connection.execute(f"""SELECT id,auditorium_id,starts_at,ends_at,purpose,status,cancelled_at,cancellation_reason
            FROM reservations WHERE {' AND '.join(conditions)}
            ORDER BY starts_at LIMIT ? OFFSET ?""", arguments).fetchall()
    return jsonify(reservations=[_owned_payload(row) for row in rows], page=page)

@reservations_blueprint.post("/reservations/<int:reservation_id>/cancel")
@require_session
@require_csrf
def cancel_reservation(reservation_id: int):
    session = _session()
    data = request.get_json(silent=True) or {}
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        row = connection.execute("""SELECT id,auditorium_id,user_id,starts_at,ends_at,purpose,status,cancelled_at,cancellation_reason
            FROM reservations WHERE id=?""", (reservation_id,)).fetchone()
        if row is None:
            return _error(404, "RESERVATION_NOT_FOUND", "La reserva no existe.")
        if row["user_id"] != session["user_id"] and session["role"] != "admin":
            return _error(403, "RESERVATION_FORBIDDEN", "No puede cancelar esta reserva.")
        if row["status"] == "cancelled":
            return jsonify(reservation=_owned_payload(row))
        if row["starts_at"] <= int(time.time()):
            return _error(400, "RESERVATION_STARTED", "Solo puede cancelar reservas futuras.")
        is_administrative = session["role"] == "admin" and row["user_id"] != session["user_id"]
        reason = data.get("reason")
        if is_administrative and (not isinstance(reason, str) or not reason.strip()):
            return _error(400, "VALIDATION_ERROR", "La cancelación administrativa requiere motivo.")
        if reason is not None and (not isinstance(reason, str) or len(reason.strip()) > 200):
            return _error(400, "VALIDATION_ERROR", "El motivo de cancelación no es válido.")
        cancelled_at = int(time.time())
        connection.execute("""UPDATE reservations SET status='cancelled',cancelled_by=?,cancelled_at=?,cancellation_reason=? WHERE id=?""", (session["user_id"], cancelled_at, reason.strip() if isinstance(reason, str) else None, reservation_id))
        row = connection.execute("""SELECT id,auditorium_id,starts_at,ends_at,purpose,status,cancelled_at,cancellation_reason
            FROM reservations WHERE id=?""", (reservation_id,)).fetchone()
    return jsonify(reservation=_owned_payload(row))
