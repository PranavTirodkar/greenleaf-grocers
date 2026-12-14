"""CSV import / export helpers."""
from __future__ import annotations

import csv
import io
import sqlite3

from . import models
from .utils import ValidationError

PRODUCT_FIELDS = ["name", "category", "unit_price", "stock_qty",
                  "reorder_level", "expiry_date"]


def export_products_csv(conn) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["product_id"] + PRODUCT_FIELDS)
    for p in models.list_products(conn):
        writer.writerow([p["product_id"], p["name"], p["category"],
                         p["unit_price"], p["stock_qty"],
                         p["reorder_level"], p["expiry_date"] or ""])
    return buf.getvalue()


def import_products_csv(conn, csv_text: str) -> dict:
    """Import products from CSV text.

    Returns a summary dict: ``{"created": n, "skipped": n, "errors": [...]}``.
    Rows with invalid data are skipped, not fatal.
    """
    reader = csv.DictReader(io.StringIO(csv_text))
    created = skipped = 0
    errors: list[str] = []
    for i, row in enumerate(reader, start=2):  # header is line 1
        try:
            models.create_product(
                conn,
                name=row.get("name", ""),
                category=row.get("category", ""),
                unit_price=row.get("unit_price", ""),
                stock_qty=row.get("stock_qty", ""),
                reorder_level=row.get("reorder_level", 0) or 0,
                expiry_date=row.get("expiry_date", "") or "",
            )
            created += 1
        except ValidationError as exc:
            skipped += 1
            errors.append(f"Line {i}: {exc}")
        except Exception as exc:  # noqa: BLE001 - report, never crash
            skipped += 1
            errors.append(f"Line {i}: {exc}")
    return {"created": created, "skipped": skipped, "errors": errors}


def export_sales_csv(conn, start_date: str = "", end_date: str = "") -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["sale_id", "sale_date", "sale_time", "user_id",
                     "total_amount", "discount"])
    for s in models.list_sales(conn, start_date, end_date, limit=100000):
        writer.writerow([s["sale_id"], s["sale_date"], s["sale_time"],
                         s["user_id"], s["total_amount"], s["discount"]])
    return buf.getvalue()