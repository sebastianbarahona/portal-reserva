"""Session-based authentication and CSRF-protected API endpoints."""
from __future__ import annotations
import hashlib, secrets, time
from functools import wraps
from typing import Any
from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash
from app.db import connect

auth_blueprint = Blueprint("auth", __name__, url_prefix="/api/auth")

def _login_blocked(key: str) -> bool:
    now = int(time.time())
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        connection.execute("DELETE FROM login_attempts WHERE attempted_at <= ?", (now - 900,))
        count = connection.execute("SELECT COUNT(*) FROM login_attempts WHERE client_key=?", (key,)).fetchone()[0]
    return count >= 5

def _login_failure(key: str) -> None:
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        connection.execute("INSERT INTO login_attempts (client_key,attempted_at) VALUES (?,?)", (key, int(time.time())))

def _login_success(key: str) -> None:
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        connection.execute("DELETE FROM login_attempts WHERE client_key=?", (key,))

def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def _error(status: int, code: str, message: str):
    return jsonify(error={"code": code, "message": message}), status

def _load_session() -> dict[str, Any] | None:
    token = request.cookies.get(current_app.config["SESSION_COOKIE_NAME"])
    if not token:
        return None
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        row = connection.execute("""SELECT sessions.id, sessions.user_id, sessions.expires_at, sessions.csrf_token,
            users.email, users.role, users.active FROM sessions LEFT JOIN users ON users.id=sessions.user_id
            WHERE sessions.token_hash=?""", (_hash(token),)).fetchone()
        if row is None:
            return None
        if row["expires_at"] <= int(time.time()) or (row["user_id"] is not None and not row["active"]):
            connection.execute("DELETE FROM sessions WHERE id=?", (row["id"],))
            return None
    return dict(row)

def _session() -> dict[str, Any] | None:
    if "portal_session" not in g:
        g.portal_session = _load_session()
    return g.portal_session

def _new_session(user_id: int | None) -> tuple[str, str]:
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        connection.execute("INSERT INTO sessions (token_hash,user_id,expires_at,csrf_token) VALUES (?,?,?,?)",
            (_hash(token), user_id, int(time.time()) + current_app.config["SESSION_TTL_SECONDS"], csrf))
    return token, csrf

def _set_cookie(response, token: str):
    response.set_cookie(current_app.config["SESSION_COOKIE_NAME"], token,
        max_age=current_app.config["SESSION_TTL_SECONDS"], httponly=True,
        secure=current_app.config["COOKIE_SECURE"], samesite="Lax", path="/")
    return response

def require_session(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if _session() is None or _session()["user_id"] is None:
            return _error(401, "AUTHENTICATION_REQUIRED", "Debe iniciar sesión.")
        return view(*args, **kwargs)
    return wrapped

def require_csrf(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        session, supplied = _session(), request.headers.get("X-CSRF-Token", "")
        if session is None or not secrets.compare_digest(supplied, session["csrf_token"]):
            return _error(403, "CSRF_INVALID", "El token CSRF no es válido.")
        return view(*args, **kwargs)
    return wrapped

def require_admin(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        session = _session()
        if session is None or session["user_id"] is None:
            return _error(401, "AUTHENTICATION_REQUIRED", "Debe iniciar sesión.")
        if session["role"] != "admin":
            return _error(403, "ADMIN_REQUIRED", "Se requiere rol de administrador.")
        return view(*args, **kwargs)
    return wrapped

@auth_blueprint.get("/csrf")
def csrf():
    session = _session()
    if session:
        return jsonify(csrf_token=session["csrf_token"])
    token, csrf_token = _new_session(None)
    return _set_cookie(jsonify(csrf_token=csrf_token), token)

@auth_blueprint.post("/login")
@require_csrf
def login():
    payload = request.get_json(silent=True) or {}
    email, password = str(payload.get("email", "")).strip().casefold(), payload.get("password", "")
    if not email or not isinstance(password, str):
        return _error(400, "VALIDATION_ERROR", "Correo y contraseña son obligatorios.")
    key = request.remote_addr or "unknown"
    if _login_blocked(key):
        return _error(429, "LOGIN_RATE_LIMITED", "Espere antes de reintentar el acceso.")
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        user = connection.execute("SELECT id,email,password_hash,role,active FROM users WHERE email=?", (email,)).fetchone()
        if user is None or not user["active"] or not check_password_hash(user["password_hash"], password):
            _login_failure(key)
            return _error(401, "INVALID_CREDENTIALS", "Credenciales inválidas.")
        old = _session()
        if old:
            connection.execute("DELETE FROM sessions WHERE id=?", (old["id"],))
    _login_success(key)
    token, csrf_token = _new_session(user["id"])
    g.portal_session = None
    response = jsonify(user={"id":user["id"],"email":user["email"],"role":user["role"]}, csrf_token=csrf_token)
    return _set_cookie(response, token)

@auth_blueprint.get("/me")
@require_session
def me():
    session = _session()
    return jsonify(user={"id":session["user_id"],"email":session["email"],"role":session["role"]}, csrf_token=session["csrf_token"])

@auth_blueprint.post("/logout")
@require_session
@require_csrf
def logout():
    session = _session()
    with connect(current_app.config["DATABASE_PATH"]) as connection:
        connection.execute("DELETE FROM sessions WHERE id=?", (session["id"],))
    response = current_app.response_class(status=204)
    response.delete_cookie(current_app.config["SESSION_COOKIE_NAME"], path="/")
    return response
