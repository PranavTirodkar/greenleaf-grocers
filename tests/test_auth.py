"""Tests for authentication and role-based access control."""
from tests.conftest import login


def test_login_success(client):
    resp = login(client, "admin", "admin123")
    assert resp.status_code == 200
    assert b"Dashboard" in resp.data


def test_login_wrong_password(client):
    resp = login(client, "admin", "nope")
    assert b"Invalid username or password" in resp.data


def test_login_unknown_user(client):
    resp = login(client, "ghost", "x")
    assert b"Invalid username or password" in resp.data


def test_logout(client):
    login(client, "admin", "admin123")
    client.get("/logout")
    resp = client.get("/dashboard")
    assert resp.status_code == 302  # redirected to login


def test_dashboard_requires_login(client):
    resp = client.get("/dashboard")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_cashier_cannot_access_products(client):
    login(client, "cashier", "cashier123")
    resp = client.get("/products/add")
    # role_required redirects to dashboard
    assert resp.status_code == 302


def test_admin_can_access_products(client):
    login(client, "admin", "admin123")
    resp = client.get("/products/add")
    assert resp.status_code == 200


def test_cashier_can_bill(client):
    login(client, "cashier", "cashier123")
    resp = client.get("/billing")
    assert resp.status_code == 200