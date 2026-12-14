"""Shared pytest fixtures: app, client, temp database, seed helpers."""
from __future__ import annotations

import os
import tempfile

import pytest

from greenleaf import create_app, models
from greenleaf.database import connect, init_db


@pytest.fixture()
def db_path():
    fd, path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    yield path
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture()
def app(db_path):
    application = create_app({
        "TESTING": True,
        "DATABASE": db_path,
        "SECRET_KEY": "test-secret",
        "WTF_CSRF_ENABLED": False,
    })
    # create_app() already seeds the default admin/cashier accounts.
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def conn(db_path):
    c = connect(db_path)
    init_db(c)
    yield c
    c.close()


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password},
                       follow_redirects=True)