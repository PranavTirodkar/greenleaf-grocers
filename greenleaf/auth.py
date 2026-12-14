"""Authentication & role-based access control.

Session-based login using werkzeug's password hashing.  Provides
``login_required`` and ``role_required`` decorators plus a small blueprint.
"""
from __future__ import annotations

from functools import wraps

from flask import (Blueprint, current_app, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash

from . import models
from .database import get_db

bp = Blueprint("auth", __name__)


def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = models.get_user(get_db(), user_id) if user_id else None


def home_url_for(user) -> str:
    """Landing page for a given user row (or the current ``g.user``)."""
    role = user["role"] if user is not None else (g.user["role"] if g.get("user") else None)
    return url_for("main.dashboard") if role == "admin" else url_for("main.billing")


def home_url() -> str:
    """Landing page for the current user's role."""
    return home_url_for(g.get("user"))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles: str):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.get("user") is None:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if g.user["role"] not in roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(home_url())
            return view(*args, **kwargs)
        return wrapped
    return decorator


@bp.before_app_request
def _before():
    load_logged_in_user()


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.get("user"):
        return redirect(home_url())
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        error = None
        user = models.get_user_by_username(get_db(), username)
        if user is None or not check_password_hash(user["password_hash"], password):
            error = "Invalid username or password."
        if error is None:
            session.clear()
            session["user_id"] = user["user_id"]
            flash(f"Welcome back, {user['username']}!", "success")
            nxt = request.args.get("next")
            return redirect(nxt or home_url_for(user))
        flash(error, "danger")
    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))