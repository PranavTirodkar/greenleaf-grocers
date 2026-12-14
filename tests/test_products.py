"""Tests for product CRUD, search and CSV import/export."""
import pytest

from greenleaf import csv_io, models
from greenleaf.utils import ValidationError


def test_create_and_get_product(conn):
    pid = models.create_product(conn, "Milk", "Dairy", 3.5, 20, 5, "2030-06-01")
    p = models.get_product(conn, pid)
    assert p["name"] == "Milk"
    assert p["stock_qty"] == 20


def test_create_product_rejects_negative_price(conn):
    with pytest.raises(ValidationError):
        models.create_product(conn, "Bad", "X", -1.0, 5)


def test_create_product_rejects_negative_stock(conn):
    with pytest.raises(ValidationError):
        models.create_product(conn, "Bad", "X", 1.0, -5)


def test_create_product_rejects_invalid_date(conn):
    with pytest.raises(ValidationError):
        models.create_product(conn, "Bad", "X", 1.0, 5, 0, "2024-13-40")


def test_update_product(conn):
    pid = models.create_product(conn, "Old", "X", 1.0, 5)
    models.update_product(conn, pid, name="New", stock_qty=50)
    p = models.get_product(conn, pid)
    assert p["name"] == "New" and p["stock_qty"] == 50


def test_delete_product(conn):
    pid = models.create_product(conn, "Temp", "X", 1.0, 5)
    models.delete_product(conn, pid)
    assert models.get_product(conn, pid) is None


def test_search_products(conn):
    models.create_product(conn, "Red Apple", "Produce", 1.0, 5)
    models.create_product(conn, "Banana", "Produce", 1.0, 5)
    results = models.list_products(conn, search="Apple")
    assert len(results) == 1 and results[0]["name"] == "Red Apple"


def test_low_stock_filter(conn):
    models.create_product(conn, "Plenty", "X", 1.0, 100, 5)
    models.create_product(conn, "Scarce", "X", 1.0, 2, 5)
    low = models.list_products(conn, low_stock_only=True)
    assert [p["name"] for p in low] == ["Scarce"]


def test_csv_import_and_export(conn):
    csv_text = (
        "name,category,unit_price,stock_qty,reorder_level,expiry_date\n"
        "Apple,Produce,1.50,10,3,2030-01-01\n"
        "BadProduct,X,-5,10,3,2030-01-01\n"
    )
    result = csv_io.import_products_csv(conn, csv_text)
    assert result["created"] == 1
    assert result["skipped"] == 1
    exported = csv_io.export_products_csv(conn)
    assert "Apple" in exported and "BadProduct" not in exported


def test_near_expiry_and_low_stock_reports(conn):
    from datetime import date, timedelta
    soon = (date.today() + timedelta(days=5)).isoformat()
    far = (date.today() + timedelta(days=400)).isoformat()
    models.create_product(conn, "ExpiringSoon", "Dairy", 1.0, 5, 1, soon)
    models.create_product(conn, "ExpiringLater", "Pantry", 1.0, 50, 1, far)
    expiring = models.near_expiry_products(conn, 15)
    assert [p["name"] for p in expiring] == ["ExpiringSoon"]

def test_unit_price_zero_rejected(conn):
    with pytest.raises(ValidationError):
        models.create_product(conn, "Free", "X", 0, 5)


def test_expired_products_detected(conn):
    from datetime import date, timedelta
    past = (date.today() - timedelta(days=3)).isoformat()
    future = (date.today() + timedelta(days=10)).isoformat()
    models.create_product(conn, "ExpiredOne", "Dairy", 1.0, 5, 1, past)
    models.create_product(conn, "FreshOne", "Dairy", 1.0, 5, 1, future)
    expired = models.expired_products(conn)
    assert [p["name"] for p in expired] == ["ExpiredOne"]
    # near-expiry (0..15) must NOT include the already-expired one
    expiring = models.near_expiry_products(conn, 15)
    assert "ExpiredOne" not in [p["name"] for p in expiring]


def test_barcode_create_and_lookup(conn):
    pid = models.create_product(conn, "Cereal", "Pantry", 3.0, 10, 2,
                                barcode="8901234567890")
    found = models.get_product_by_barcode(conn, "8901234567890")
    assert found is not None and found["product_id"] == pid
    assert models.get_product_by_barcode(conn, "000") is None


def test_duplicate_barcode_rejected(conn):
    models.create_product(conn, "A", "X", 1.0, 5, 1, barcode="111")
    with pytest.raises(ValidationError):
        models.create_product(conn, "B", "X", 1.0, 5, 1, barcode="111")
