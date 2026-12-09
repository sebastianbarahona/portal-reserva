from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify

from app.auth import auth_blueprint
from app.configuration import configuration_blueprint
from app.db import apply_migrations, database_is_available
from app.users import users_blueprint
from app.reservations import reservations_blueprint


def create_app(test_config: dict[str, str] | None = None) -> Flask:
    """Create the portal API application."""
    app = Flask(__name__)
    app.config.from_mapping(DATABASE_PATH=os.environ.get("DATABASE_PATH", str(Path("data") / "reservas.sqlite3")),
        SESSION_COOKIE_NAME="portal_session", SESSION_TTL_SECONDS=int(os.environ.get("SESSION_TTL_SECONDS", "28800")),
        COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").casefold() == "true")
    if test_config:
        app.config.update(test_config)

    apply_migrations(app.config["DATABASE_PATH"])
    app.register_blueprint(auth_blueprint)
    app.register_blueprint(users_blueprint)
    app.register_blueprint(configuration_blueprint)
    app.register_blueprint(reservations_blueprint)

    @app.get("/api/health")
    def health():
        if not database_is_available(app.config["DATABASE_PATH"]):
            return jsonify(status="unavailable"), 503
        return jsonify(status="ok"), 200

    return app
