"""Flask application factory."""
from __future__ import annotations

import os
from pathlib import Path

from flask import Flask

from . import auth, database, routes


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "greenleaf-dev-secret-change-me"),
        # Single source of truth for the DB path (absolute, project-root based).
        DATABASE=database.resolve_db_path(),
    )

    if test_config:
        app.config.from_mapping(test_config)

    # Make sure the parent directory of the SQLite file exists.
    Path(app.config["DATABASE"]).resolve().parent.mkdir(parents=True, exist_ok=True)

    database.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(routes.bp)

    # Create the schema and default accounts on first run (idempotent).
    with app.app_context():
        from .database import get_db
        conn = get_db()
        database.init_db(conn)
        database.ensure_default_users(conn)

    return app