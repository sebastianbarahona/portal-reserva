"""Administrative user-management endpoints."""
from __future__ import annotations
import time
import sqlite3
from flask import Blueprint, current_app, jsonify, request
from werkzeug.security import generate_password_hash
from app.admin import InitialAdminError, normalize_email, validate_password
from app.auth import _error, _session, require_admin, require_csrf
from app.db import connect
from app.configuration import log_change

users_blueprint = Blueprint("users", __name__, url_prefix="/api/admin/users")

def _payload(row):
    return {"id":row["id"], "email":row["email"], "role":row["role"], "active":bool(row["active"]), "created_at":row["created_at"]}

def _page():
    try:
        value = int(request.args.get("page", "1"))
    except ValueError:
        value = 0
    if value < 1:
        raise ValueError
    return value

@users_blueprint.get("")
@require_admin
def list_users():
    try:
        page = _page()
    except ValueError:
        return _error(400, "VALIDATION_ERROR", "La página debe ser un entero positivo.")
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        rows = connection.execute("SELECT id,email,role,active,created_at FROM users ORDER BY id LIMIT 50 OFFSET ?", ((page-1)*50,)).fetchall()
    return jsonify(users=[_payload(row) for row in rows], page=page)

@users_blueprint.post("")
@require_admin
@require_csrf
def create_user():
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("email"), str) or not isinstance(data.get("password"), str):
        return _error(400, "VALIDATION_ERROR", "Correo y contraseña son obligatorios.")
    role = data.get("role", "user")
    if role not in ("user", "admin"):
        return _error(400, "VALIDATION_ERROR", "El rol debe ser user o admin.")
    try:
        email = normalize_email(data["email"])
        validate_password(data["password"])
    except InitialAdminError as error:
        return _error(400, "VALIDATION_ERROR", str(error))
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        try:
            cursor = connection.execute("INSERT INTO users (email,password_hash,role,active,created_at) VALUES (?,?,?,1,?)", (email, generate_password_hash(data["password"], method="scrypt"), role, int(time.time())))
        except sqlite3.IntegrityError:
            return _error(409, "EMAIL_ALREADY_EXISTS", "El correo ya está registrado.")
        row = connection.execute("SELECT id,email,role,active,created_at FROM users WHERE id=?", (cursor.lastrowid,)).fetchone()
        log_change(connection, "create_user", "user", str(row["id"]), {"role": role})
    return jsonify(user=_payload(row)), 201

@users_blueprint.patch("/<int:user_id>")
@require_admin
@require_csrf
def update_user(user_id: int):
    data = request.get_json(silent=True) or {}
    if not data or set(data) - {"active", "password", "role"}:
        return _error(400, "VALIDATION_ERROR", "Indique active, password o role.")
    if "active" in data and not isinstance(data["active"], bool):
        return _error(400, "VALIDATION_ERROR", "active debe ser booleano.")
    if "password" in data:
        if not isinstance(data["password"], str):
            return _error(400, "VALIDATION_ERROR", "password debe ser texto.")
        try:
            validate_password(data["password"])
        except InitialAdminError as error:
            return _error(400, "VALIDATION_ERROR", str(error))
    if "role" in data and data["role"] not in ("user", "admin"):
        return _error(400, "VALIDATION_ERROR", "El rol debe ser user o admin.")
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        user = connection.execute("SELECT id,email,role,active,created_at FROM users WHERE id=?", (user_id,)).fetchone()
        if user is None:
            return _error(404, "USER_NOT_FOUND", "La cuenta no existe.")
        removes_last_admin = user["role"] == "admin" and user["active"] and (data.get("active") is False or data.get("role") == "user")
        if removes_last_admin:
            active_admins = connection.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND active=1").fetchone()[0]
            if active_admins <= 1:
                return _error(409, "LAST_ADMIN", "No se puede desactivar el último administrador activo.")
        if "active" in data:
            connection.execute("UPDATE users SET active=? WHERE id=?", (int(data["active"]), user_id))
        if "password" in data:
            connection.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(data["password"], method="scrypt"), user_id))
        if "role" in data:
            connection.execute("UPDATE users SET role=? WHERE id=?", (data["role"], user_id))
        if "active" in data or "password" in data or "role" in data:
            connection.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        row = connection.execute("SELECT id,email,role,active,created_at FROM users WHERE id=?", (user_id,)).fetchone()
        log_change(connection, "update_user", "user", str(user_id), {"active": row["active"], "role": row["role"]})
    return jsonify(user=_payload(row))


@users_blueprint.delete("/<int:user_id>")
@require_admin
@require_csrf
def delete_user(user_id: int):
    if user_id == _session()["user_id"]:
        return _error(409, "SELF_DELETION_FORBIDDEN", "No puede eliminar su propia cuenta mientras tiene la sesión activa.")
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        user = connection.execute("SELECT id,email,role,active FROM users WHERE id=?", (user_id,)).fetchone()
        if user is None:
            return _error(404, "USER_NOT_FOUND", "La cuenta no existe.")
        if user["role"] == "admin" and user["active"]:
            active_admins = connection.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND active=1").fetchone()[0]
            if active_admins <= 1:
                return _error(409, "LAST_ADMIN", "No se puede eliminar el último administrador activo.")
        has_history = connection.execute(
            "SELECT EXISTS(SELECT 1 FROM reservations WHERE user_id=?) OR EXISTS(SELECT 1 FROM audit_log WHERE actor_user_id=?)",
            (user_id, user_id),
        ).fetchone()[0]
        if has_history:
            return _error(409, "USER_HAS_HISTORY", "No puede eliminar una cuenta con reservas o registros de auditoría; desactívela en su lugar.")
        connection.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        connection.execute("DELETE FROM users WHERE id=?", (user_id,))
        log_change(connection, "delete_user", "user", str(user_id), {"email": user["email"]})
    return "", 204
