"""Tests for the analytics / reporting layer."""
from datetime import date, timedelta

from greenleaf import models, reports


def _seed_sales(conn):
    uid = models.create_user(conn, "u", "h", "cashier")
    p1 = models.create_product(conn, "Apple", "Produce", 2.0, 100, 5)
    p2 = models.create_product(conn, "Bread", "Bakery", 3.0, 100, 5)
    today = date.today()
    models.create_sale(conn, [models.CartItem(p1, 4)], uid,
                       sale_date=today.isoformat(), sale_time="09:00:00")
    models.create_sale(conn, [models.CartItem(p1, 2), models.CartItem(p2, 1)], uid,
                       sale_date=today.isoformat(), sale_time="10:00:00")
    models.create_sale(conn, [models.CartItem(p2, 5)], uid,
                       sale_date=(today - timedelta(days=40)).isoformat(),
                       sale_time="11:00:00")
    return uid


def test_daily_revenue(conn):
    _seed_sales(conn)
    df = reports.daily_revenue(conn)
    assert not df.empty
    today_row = df[df["sale_date"] == date.today()].iloc[0]
    assert today_row["bills"] == 2
    assert today_row["revenue"] == 8.0 + 7.0  # (4*2) + (2*2 + 1*3)


def test_monthly_revenue(conn):
    _seed_sales(conn)
    df = reports.monthly_revenue(conn)
    assert len(df) >= 1
    assert df["revenue"].sum() > 0


def test_top_products(conn):
    _seed_sales(conn)
    top = reports.top_products(conn)
    # Apple sold 4+2=6 units, Bread 1+5=6 units
    assert set(top["product_name"]) == {"Apple", "Bread"}
    assert top["quantity"].sum() == 12


def test_category_share_sums_to_100(conn):
    _seed_sales(conn)
    share = reports.category_share(conn)
    assert abs(share["share_pct"].sum() - 100.0) < 0.5


def test_kpi_summary(conn):
    _seed_sales(conn)
    k = reports.kpi_summary(conn)
    assert k["total_revenue"] > 0
    assert k["total_bills"] == 3
    assert k["average_bill"] == round(k["total_revenue"] / 3, 2)


def test_slow_moving_products(conn):
    _seed_sales(conn)
    # add a product with no sales
    models.create_product(conn, "Ghost", "Snacks", 1.0, 10, 2)
    slow = reports.slow_moving_products(conn, 30)
    assert "Ghost" in set(slow["product_name"])


def test_chart_returns_data_uri(conn):
    _seed_sales(conn)
    uri = reports.chart_daily_revenue(conn)
    assert uri.startswith("data:image/png;base64,")

def test_forecast_sales_returns_seven_days(conn):
    _seed_sales(conn)
    fc = reports.forecast_sales(conn, 7)
    assert len(fc) == 7
    assert (fc["forecast"] >= 0).all()
    # dates are in the future and strictly increasing
    assert fc["date"].is_monotonic_increasing
    assert fc["date"].iloc[0] > date.today()


def test_forecast_empty_db_is_zero(conn):
    fc = reports.forecast_sales(conn, 7)
    assert len(fc) == 7
    assert (fc["forecast"] == 0).all()
