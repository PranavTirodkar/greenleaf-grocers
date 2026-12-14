"""Low-stock email alerts (bonus feature).

Sends a summary email of products at/below their reorder level using the
standard-library :mod:`smtplib`.  Configuration is read from the Flask app
config so it works with environment variables in production:

    SMTP_HOST, SMTP_PORT (default 587), SMTP_USER, SMTP_PASSWORD,
    ALERT_EMAIL_FROM, ALERT_EMAIL_TO

When SMTP is not configured the function degrades gracefully and returns a
helpful message instead of raising.
"""
from __future__ import annotations

import smtplib
from email.mime.text import MIMEText

from flask import current_app

from . import models


def _config() -> dict:
    c = current_app.config
    return {
        "host": c.get("SMTP_HOST"),
        "port": int(c.get("SMTP_PORT", 587)),
        "user": c.get("SMTP_USER"),
        "password": c.get("SMTP_PASSWORD"),
        "from": c.get("ALERT_EMAIL_FROM") or c.get("SMTP_USER"),
        "to": c.get("ALERT_EMAIL_TO") or c.get("SMTP_USER"),
        "use_ssl": bool(c.get("SMTP_USE_SSL", False)),
    }


def build_low_stock_email(conn) -> tuple[str, str]:
    """Return (subject, body) for the current low-stock situation."""
    rows = models.low_stock_products(conn)
    subject = f"GreenLeaf Grocers — {len(rows)} low-stock item(s)"
    if not rows:
        return subject, "All products are above their reorder level."
    lines = ["Low-stock products to reorder:", ""]
    for p in rows:
        lines.append(f"- {p['name']} ({p['category']}): "
                     f"{p['stock_qty']} left, reorder at {p['reorder_level']}")
    lines += ["", "— GreenLeaf Grocers automated alert"]
    return subject, "\n".join(lines)


def send_low_stock_email(conn) -> tuple[bool, str]:
    """Send the low-stock alert.  Returns (sent, message)."""
    cfg = _config()
    subject, body = build_low_stock_email(conn)

    if not cfg["host"] or not cfg["to"]:
        return False, ("Email not configured. Set SMTP_HOST, SMTP_USER, "
                       "SMTP_PASSWORD and ALERT_EMAIL_TO (see README). "
                       f"Preview:\n{body}")

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = cfg["from"] or cfg["user"]
    msg["To"] = cfg["to"]

    try:
        if cfg["use_ssl"]:
            server = smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15)
        else:
            server = smtplib.SMTP(cfg["host"], cfg["port"], timeout=15)
            server.starttls()
        with server:
            if cfg["user"]:
                server.login(cfg["user"], cfg["password"] or "")
            server.sendmail(msg["From"], [cfg["to"]], msg.as_string())
        return True, f"Low-stock alert email sent to {cfg['to']}."
    except Exception as exc:  # noqa: BLE001 - surface a friendly message
        return False, f"Failed to send email: {exc}"