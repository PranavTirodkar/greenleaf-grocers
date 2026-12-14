"""Tests for billing logic, stock deduction and validation."""
import pytest

from greenleaf import models
from greenleaf.utils import ValidationError


def _product(conn, name="Test Apple", price=2.0, stock=10, reorder=3):
    return models.create_product(conn, name=name, category="Produce",
                                 unit_price=price, stock_qty=stock,
                                 reorder_level=reorder, expiry_date="2030-01-01")


def _user(conn):
    return models.create_user(conn, "u1", "hash", "cashier")


def test_create_sale_deducts_stock(conn):
    pid = _product(conn, stock=10)
    uid = _user(conn)
    sale_id = models.create_sale(conn, [models.CartItem(pid, 3)], uid)
    assert models.get_product(conn, pid)["stock_qty"] == 7
    assert models.get_sale(conn, sale_id)["total_amount"] == pytest.approx(6.0)


def test_sale_multiple_items_total(conn):
    a = _product(conn, "A", price=1.5, stock=10)
    b = _product(conn, "B", price=4.0, stock=10)
    uid = _user(conn)
    sale_id = models.create_sale(conn, [models.CartItem(a, 2), models.CartItem(b, 1)], uid)
    assert models.get_sale(conn, sale_id)["total_amount"] == pytest.approx(7.0)


def test_discount_applied(conn):
    pid = _product(conn, price=10.0, stock=5)
    uid = _user(conn)
    sale_id = models.create_sale(conn, [models.CartItem(pid, 1)], uid, discount=2.5)
    assert models.get_sale(conn, sale_id)["total_amount"] == pytest.approx(7.5)


def test_reject_selling_more_than_stock(conn):
    pid = _product(conn, stock=2)
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [models.CartItem(pid, 5)], uid)
    # stock unchanged after rollback
    assert models.get_product(conn, pid)["stock_qty"] == 2


def test_reject_negative_quantity(conn):
    pid = _product(conn, stock=5)
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [models.CartItem(pid, -3)], uid)


def test_reject_zero_quantity(conn):
    pid = _product(conn)
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [models.CartItem(pid, 0)], uid)


def test_reject_empty_bill(conn):
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [], uid)


def test_discount_cannot_exceed_subtotal(conn):
    pid = _product(conn, price=3.0, stock=5)
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [models.CartItem(pid, 1)], uid, discount=99)


def test_sale_rolls_back_on_failure(conn):
    good = _product(conn, "Good", stock=10)
    bad = _product(conn, "Bad", stock=0)
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [models.CartItem(good, 2), models.CartItem(bad, 1)], uid)
    # nothing deducted
    assert models.get_product(conn, good)["stock_qty"] == 10

def test_percent_discount(conn):
    pid = _product(conn, price=10.0, stock=5)
    uid = _user(conn)
    sale_id = models.create_sale(conn, [models.CartItem(pid, 2)], uid,
                                 discount=10, discount_type="percent")
    # subtotal 20, 10% = 2 -> total 18
    assert models.get_sale(conn, sale_id)["total_amount"] == pytest.approx(18.0)
    assert models.get_sale(conn, sale_id)["discount"] == pytest.approx(2.0)


def test_percent_discount_over_100_rejected(conn):
    pid = _product(conn, price=10.0, stock=5)
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [models.CartItem(pid, 1)], uid,
                           discount=150, discount_type="percent")


def test_fixed_discount_exceeding_subtotal_rejected(conn):
    pid = _product(conn, price=5.0, stock=5)
    uid = _user(conn)
    with pytest.raises(ValidationError):
        models.create_sale(conn, [models.CartItem(pid, 1)], uid,
                           discount=6, discount_type="fixed")
