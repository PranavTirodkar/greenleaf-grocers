"""Database layer: connection management and schema creation.

Uses the standard-library ``sqlite3`` module so there is no extra ORM
dependency.  Connections are configured with ``Row`` factories so rows can
be accessed by column name.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from flask import current_app, g
from werkzeug.security import generate_password_hash

# ---------------------------------------------------------------------------
# Path resolution (single source of truth)
# ---------------------------------------------------------------------------
# The project root is the parent of this package directory.  Resolving an
# ABSOLUTE path here guarantees the app, the seed script and any CLI command
# all operate on the exact same SQLite file, regardless of the directory the
# process was launched from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = str(PROJECT_ROOT / "greenleaf.sqlite3")

# Default accounts created automatically when the database is initialised.
DEFAULT_USERS = [
    ("admin", "admin123", "admin"),
    ("cashier", "cashier123", "cashier"),
]


def resolve_db_path(path: str | None = None) -> str:
    """Return an absolute database path, defaulting to :data:`DEFAULT_DB_PATH`.

    Resolution order: explicit *path* argument, then the ``GREENLEAF_DB``
    environment variable, then :data:`DEFAULT_DB_PATH`.  Relative paths are
    resolved against the project root.
    """
    if not path:
        path = os.environ.get("GREENLEAF_DB")
    if not path:
        return DEFAULT_DB_PATH
    p = Path(path)
    return str(p if p.is_absolute() else (PROJECT_ROOT / p))


def get_db() -> sqlite3.Connection:
    """Return the request-scoped SQLite connection, opening it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exc: BaseException | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def connect(path: str | None = None) -> sqlite3.Connection:
    """Open a standalone connection (used by scripts, seeders and tests)."""
    conn = sqlite3.connect(resolve_db_path(path), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('admin', 'cashier')),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    phone       TEXT,
    email       TEXT
);

CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    category      TEXT    NOT NULL,
    unit_price    REAL    NOT NULL CHECK (unit_price > 0),
    stock_qty     INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 0 CHECK (reorder_level >= 0),
    expiry_date   TEXT,
    barcode       TEXT UNIQUE,
    supplier_id   INTEGER REFERENCES suppliers(supplier_id) ON DELETE SET NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_date    TEXT    NOT NULL,
    sale_time    TEXT    NOT NULL,
    user_id      INTEGER NOT NULL REFERENCES users(user_id),
    total_amount REAL    NOT NULL CHECK (total_amount >= 0),
    discount     REAL    NOT NULL DEFAULT 0 CHECK (discount >= 0),
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sale_items (
    sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id      INTEGER NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    product_id   INTEGER NOT NULL REFERENCES products(product_id),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    price        REAL    NOT NULL CHECK (price >= 0)
);

CREATE INDEX IF NOT EXISTS idx_products_category  ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_expiry    ON products(expiry_date);
CREATE INDEX IF NOT EXISTS idx_sales_date         ON sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_sale_items_sale    ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id);
"""


def migrate_db(conn: sqlite3.Connection) -> None:
    """Apply lightweight, idempotent migrations to an existing database.

    Adds the ``barcode`` column to ``products`` for databases created before
    the bonus barcode feature existed.
    """
    cols = {row[1] for row in conn.execute("PRAGMA table_info(products)")}
    if "barcode" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN barcode TEXT")
    conn.commit()


def init_db(conn: sqlite3.Connection) -> None:
    """Create all tables and indexes on *conn* (and migrate old schemas)."""
    conn.executescript(SCHEMA)
    migrate_db(conn)
    conn.commit()


def ensure_default_users(conn: sqlite3.Connection) -> None:
    """Idempotently create the demo accounts if they are missing.

    Uses an existence check per username so it is safe to call on every
    startup.  Passwords are hashed with werkzeug's ``generate_password_hash``,
    matching the verification done at login (``check_password_hash``).
    """
    for username, password, role in DEFAULT_USERS:
        exists = conn.execute(
            "SELECT 1 FROM users WHERE username = ?", (username,)
        ).fetchone()
        if exists is None:
            conn.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), role),
            )
    conn.commit()


def init_app(app) -> None:
    """Register teardown + CLI hooks on the Flask *app*."""
    app.teardown_appcontext(close_db)

    from flask.cli import with_appcontext
    import click

    @click.command("init-db")
    @with_appcontext
    def init_db_command() -> None:
        """Create the database schema."""
        init_db(get_db())
        click.echo("Database initialised.")

    app.cli.add_command(init_db_command)