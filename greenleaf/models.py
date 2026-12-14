"""Data-access functions (the "models" layer).

Every function takes an open ``sqlite3.Connection`` so the same code works
for the live database, the seed script and the test suite.
"""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Iterable

from .utils import (
    ValidationError,
    days_until,
    is_valid_date,
    parse_date,
    require_non_negative_float,
    require_non_negative_int,
    require_positive_float,
    require_positive_int,
    require_text,
)

# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def create_user(conn: sqlite3.Connection, username: str, password_hash: str,
                role: str = "cashier") -> int:
    if role not in ("admin", "cashier"):
        raise ValidationError("Role must be 'admin' or 'cashier'.")
    username = require_text(username, "Username", 60)
    cur = conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, password_hash, role),
    )
    conn.commit()
    return cur.lastrowid


def get_user_by_username(conn: sqlite3.Connection, username: str):
    return conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()


def get_user(conn: sqlite3.Connection, user_id: int):
    return conn.execute(
        "SELECT * FROM users WHERE user_id = ?", (user_id,)
    ).fetchone()


def count_users(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------

def create_supplier(conn, name, phone="", email="") -> int:
    name = require_text(name, "Supplier name")
    cur = conn.execute(
        "INSERT INTO suppliers (name, phone, email) VALUES (?, ?, ?)",
        (name, phone, email),
    )
    conn.commit()
    return cur.lastrowid


def list_suppliers(conn):
    return conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall()


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

def create_product(conn, name, category, unit_price, stock_qty,
                   reorder_level=0, expiry_date="", supplier_id=None,
                   barcode="") -> int:
    name = require_text(name, "Product name")
    category = require_text(category, "Category", 60)
    unit_price = require_positive_float(unit_price, "Unit price")
    stock_qty = require_non_negative_int(stock_qty, "Stock quantity")
    reorder_level = require_non_negative_int(reorder_level, "Reorder level")
    expiry = expiry_date or None
    if expiry and not is_valid_date(expiry):
        raise ValidationError("Invalid expiry date. Expected YYYY-MM-DD.")
    barcode = (barcode or "").strip() or None
    if barcode:
        dup = conn.execute(
            "SELECT 1 FROM products WHERE barcode = ?", (barcode,)
        ).fetchone()
        if dup:
            raise ValidationError(f"Barcode '{barcode}' already in use.")
    cur = conn.execute(
        """INSERT INTO products
           (name, category, unit_price, stock_qty, reorder_level, expiry_date,
            barcode, supplier_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (name, category, unit_price, stock_qty, reorder_level, expiry,
         barcode, supplier_id),
    )
    conn.commit()
    return cur.lastrowid


def get_product(conn, product_id: int):
    return conn.execute(
        "SELECT * FROM products WHERE product_id = ?", (product_id,)
    ).fetchone()


def get_product_by_barcode(conn, barcode: str):
    if not barcode:
        return None
    return conn.execute(
        "SELECT * FROM products WHERE barcode = ?", (barcode.strip(),)
    ).fetchone()


def list_products(conn, search: str = "", category: str = "",
                  low_stock_only: bool = False):
    sql = "SELECT * FROM products WHERE 1=1"
    params: list = []
    if search:
        sql += " AND (name LIKE ? OR category LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if category:
        sql += " AND category = ?"
        params.append(category)
    if low_stock_only:
        sql += " AND stock_qty <= reorder_level"
    sql += " ORDER BY name COLLATE NOCASE"
    return conn.execute(sql, params).fetchall()


def update_product(conn, product_id, **fields) -> None:
    """Update whitelisted product fields."""
    allowed = {"name", "category", "unit_price", "stock_qty",
               "reorder_level", "expiry_date", "supplier_id", "barcode"}
    sets, params = [], []
    for key, value in fields.items():
        if key not in allowed:
            continue
        if key in ("name", "category"):
            value = require_text(value, key)
        elif key == "unit_price":
            value = require_positive_float(value, "Unit price")
        elif key in ("stock_qty", "reorder_level"):
            value = require_non_negative_int(value, key)
        elif key == "expiry_date":
            value = value or None
            if value and not is_valid_date(value):
                raise ValidationError("Invalid expiry date. Expected YYYY-MM-DD.")
        elif key == "barcode":
            value = (value or "").strip() or None
            if value:
                dup = conn.execute(
                    "SELECT 1 FROM products WHERE barcode = ? AND product_id != ?",
                    (value, product_id),
                ).fetchone()
                if dup:
                    raise ValidationError(f"Barcode '{value}' already in use.")
        sets.append(f"{key} = ?")
        params.append(value)
    if not sets:
        raise ValidationError("No valid fields supplied.")
    params.append(product_id)
    conn.execute(f"UPDATE products SET {', '.join(sets)} WHERE product_id = ?", params)
    conn.commit()


def delete_product(conn, product_id: int) -> None:
    conn.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
    conn.commit()


def list_categories(conn) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT category FROM products ORDER BY category"
    ).fetchall()
    return [r[0] for r in rows]


def low_stock_products(conn):
    return conn.execute(
        "SELECT * FROM products WHERE stock_qty <= reorder_level ORDER BY stock_qty"
    ).fetchall()


def near_expiry_products(conn, within_days: int = 15):
    """Products expiring within *within_days* (and not already expired)."""
    today = date.today()
    rows = conn.execute(
        "SELECT * FROM products WHERE expiry_date IS NOT NULL"
    ).fetchall()
    result = []
    for r in rows:
        d = days_until(r["expiry_date"], today)
        if d is not None and 0 <= d <= within_days:
            result.append(r)
    result.sort(key=lambda r: r["expiry_date"])
    return result


def expired_products(conn):
    """Products whose expiry_date is already in the past."""
    today = date.today()
    rows = conn.execute(
        "SELECT * FROM products WHERE expiry_date IS NOT NULL"
    ).fetchall()
    result = [r for r in rows
              if (days_until(r["expiry_date"], today) or 0) < 0]
    result.sort(key=lambda r: r["expiry_date"])
    return result


# ---------------------------------------------------------------------------
# Billing / Sales
# ---------------------------------------------------------------------------

class CartItem:
    """Lightweight value object for a line in the cart."""

    __slots__ = ("product_id", "quantity")

    def __init__(self, product_id: int, quantity: int):
        self.product_id = product_id
        self.quantity = quantity


def _line_price(conn, product_id: int) -> float:
    row = conn.execute(
        "SELECT unit_price FROM products WHERE product_id = ?", (product_id,)
    ).fetchone()
    if row is None:
        raise ValidationError(f"Product {product_id} does not exist.")
    return row["unit_price"]


def resolve_discount(subtotal: float, discount: float,
                     discount_type: str = "fixed") -> float:
    """Return the concrete discount amount for *subtotal*.

    *discount_type* is ``"fixed"`` (amount in dollars) or ``"percent"``
    (0-100).  Raises ValidationError on bad input.
    """
    discount = require_non_negative_float(discount, "Discount")
    if discount_type not in ("fixed", "percent"):
        raise ValidationError("Discount type must be 'fixed' or 'percent'.")
    if discount_type == "percent":
        if discount > 100:
            raise ValidationError("Percentage discount cannot exceed 100%.")
        amount = round(subtotal * discount / 100.0, 2)
    else:
        amount = discount
    if amount > subtotal:
        raise ValidationError("Discount cannot exceed the subtotal.")
    return amount


def preview_totals(conn, items: Iterable[CartItem], discount: float = 0.0,
                   discount_type: str = "fixed"):
    """Return (subtotal, discount_amount, total) without touching the DB."""
    subtotal = 0.0
    for item in items:
        item.quantity = require_positive_int(item.quantity, "Quantity")
        subtotal += _line_price(conn, item.product_id) * item.quantity
    subtotal = round(subtotal, 2)
    amount = resolve_discount(subtotal, discount, discount_type)
    total = round(subtotal - amount, 2)
    return subtotal, amount, total


def create_sale(conn, items: Iterable[CartItem], user_id: int,
                discount: float = 0.0, discount_type: str = "fixed",
                sale_date: str | None = None,
                sale_time: str | None = None) -> int:
    """Create a sale atomically: validate, deduct stock, write rows.

    Raises ValidationError for bad input; rolls back on any failure.
    """
    items = list(items)
    if not items:
        raise ValidationError("Cannot create an empty bill.")

    # Validate everything up-front against current stock.
    for item in items:
        item.quantity = require_positive_int(item.quantity, "Quantity")
        row = conn.execute(
            "SELECT stock_qty, unit_price FROM products WHERE product_id = ?",
            (item.product_id,),
        ).fetchone()
        if row is None:
            raise ValidationError(f"Product {item.product_id} does not exist.")
        if item.quantity > row["stock_qty"]:
            raise ValidationError(
                f"Only {row['stock_qty']} units of product {item.product_id} "
                f"are available (requested {item.quantity})."
            )

    subtotal, discount, total = preview_totals(conn, items, discount, discount_type)

    if sale_date is None or sale_time is None:
        from .utils import now_parts
        d, t = now_parts()
        sale_date = sale_date or d
        sale_time = sale_time or t
    if not is_valid_date(sale_date):
        raise ValidationError("Invalid sale date.")

    try:
        cur = conn.execute(
            """INSERT INTO sales (sale_date, sale_time, user_id, total_amount, discount)
               VALUES (?, ?, ?, ?, ?)""",
            (sale_date, sale_time, user_id, total, discount),
        )
        sale_id = cur.lastrowid
        for item in items:
            price = _line_price(conn, item.product_id)
            conn.execute(
                """INSERT INTO sale_items (sale_id, product_id, quantity, price)
                   VALUES (?, ?, ?, ?)""",
                (sale_id, item.product_id, item.quantity, price),
            )
            conn.execute(
                "UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ?",
                (item.quantity, item.product_id),
            )
        conn.commit()
        return sale_id
    except Exception:
        conn.rollback()
        raise


def get_sale(conn, sale_id: int):
    return conn.execute("SELECT * FROM sales WHERE sale_id = ?", (sale_id,)).fetchone()


def get_sale_items(conn, sale_id: int):
    return conn.execute(
        """SELECT si.*, p.name AS product_name
           FROM sale_items si JOIN products p ON p.product_id = si.product_id
           WHERE si.sale_id = ?""",
        (sale_id,),
    ).fetchall()


def list_sales(conn, start_date: str = "", end_date: str = "", limit: int = 200):
    sql = "SELECT * FROM sales WHERE 1=1"
    params: list = []
    if start_date:
        sql += " AND sale_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND sale_date <= ?"
        params.append(end_date)
    sql += " ORDER BY sale_date DESC, sale_time DESC LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()


def count_sales(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]