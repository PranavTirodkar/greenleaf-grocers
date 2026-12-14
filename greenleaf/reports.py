"""Analytics & reporting layer.

Loads data with :mod:`pandas` and renders charts with matplotlib (Agg
backend so it works head-less).  Charts are returned as base64-encoded PNG
data URIs that templates can embed directly.
"""
from __future__ import annotations

import base64
import io
import sqlite3
from datetime import date, timedelta

import matplotlib

matplotlib.use("Agg")  # head-less backend
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PALETTE = ["#2e7d32", "#66bb6a", "#a5d6a7", "#ffb74d", "#ef5350",
           "#42a5f5", "#ab47bc", "#26a69a"]


def _fig_to_uri(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=110)
    plt.close(fig)
    buf.seek(0)
    return "data:image/png;base64," + base64.b64encode(buf.read()).decode("ascii")


def _style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_sales_items(conn, start_date: str = "", end_date: str = "") -> pd.DataFrame:
    """Return a denormalised sale-items dataframe."""
    sql = """
        SELECT si.sale_item_id, s.sale_id, s.sale_date, s.sale_time,
               s.user_id, s.discount, p.product_id, p.name AS product_name,
               p.category, si.quantity, si.price,
               (si.quantity * si.price) AS line_total
        FROM sale_items si
        JOIN sales s    ON s.sale_id = si.sale_id
        JOIN products p ON p.product_id = si.product_id
        WHERE 1=1
    """
    params: list = []
    if start_date:
        sql += " AND s.sale_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND s.sale_date <= ?"
        params.append(end_date)
    df = pd.read_sql_query(sql, conn, params=params)
    if not df.empty:
        df["sale_date"] = pd.to_datetime(df["sale_date"]).dt.date
    return df


def load_sales(conn, start_date: str = "", end_date: str = "") -> pd.DataFrame:
    sql = "SELECT * FROM sales WHERE 1=1"
    params: list = []
    if start_date:
        sql += " AND sale_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND sale_date <= ?"
        params.append(end_date)
    df = pd.read_sql_query(sql, conn, params=params)
    if not df.empty:
        df["sale_date"] = pd.to_datetime(df["sale_date"]).dt.date
    return df


# ---------------------------------------------------------------------------
# Core analytics
# ---------------------------------------------------------------------------

def daily_revenue(conn, start_date="", end_date="") -> pd.DataFrame:
    df = load_sales(conn, start_date, end_date)
    if df.empty:
        return pd.DataFrame(columns=["sale_date", "revenue", "bills"])
    g = (df.groupby("sale_date")
           .agg(revenue=("total_amount", "sum"), bills=("sale_id", "nunique"))
           .reset_index()
           .sort_values("sale_date"))
    g["revenue"] = g["revenue"].round(2)
    return g


def monthly_revenue(conn, start_date="", end_date="") -> pd.DataFrame:
    df = load_sales(conn, start_date, end_date)
    if df.empty:
        return pd.DataFrame(columns=["month", "revenue", "bills"])
    df = df.copy()
    df["month"] = pd.to_datetime(df["sale_date"]).dt.strftime("%Y-%m")
    g = (df.groupby("month")
           .agg(revenue=("total_amount", "sum"), bills=("sale_id", "nunique"))
           .reset_index().sort_values("month"))
    g["revenue"] = g["revenue"].round(2)
    return g


def top_products(conn, start_date="", end_date="", n: int = 10) -> pd.DataFrame:
    df = load_sales_items(conn, start_date, end_date)
    cols = ["product_id", "product_name", "category", "quantity", "revenue"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    g = (df.groupby(["product_id", "product_name", "category"])
           .agg(quantity=("quantity", "sum"),
                revenue=("line_total", "sum"))
           .reset_index()
           .sort_values("quantity", ascending=False)
           .head(n))
    g["revenue"] = g["revenue"].round(2)
    return g[cols]


def category_share(conn, start_date="", end_date="") -> pd.DataFrame:
    df = load_sales_items(conn, start_date, end_date)
    if df.empty:
        return pd.DataFrame(columns=["category", "revenue", "share_pct",
                                     "quantity", "qty_share_pct"])
    g = (df.groupby("category")
           .agg(revenue=("line_total", "sum"), quantity=("quantity", "sum"))
           .reset_index())
    total = g["revenue"].sum()
    g["share_pct"] = (g["revenue"] / total * 100).round(2) if total else 0.0
    g["revenue"] = g["revenue"].round(2)
    qtotal = g["quantity"].sum()
    g["qty_share_pct"] = (g["quantity"] / qtotal * 100).round(2) if qtotal else 0.0
    return g.sort_values("revenue", ascending=False)


def slow_moving_products(conn, days: int = 30) -> pd.DataFrame:
    """Products with little or no sales in the last *days* days."""
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    sql = """
        SELECT p.product_id, p.name AS product_name, p.category,
               p.stock_qty, p.unit_price,
               COALESCE(SUM(si.quantity), 0) AS qty_sold
        FROM products p
        LEFT JOIN sale_items si ON si.product_id = p.product_id
        LEFT JOIN sales s ON s.sale_id = si.sale_id AND s.sale_date >= ?
        GROUP BY p.product_id
        HAVING qty_sold <= 2
        ORDER BY qty_sold ASC, p.stock_qty DESC
    """
    df = pd.read_sql_query(sql, conn, params=(cutoff,))
    return df


# ---------------------------------------------------------------------------
# Sales forecasting (next N days)
# ---------------------------------------------------------------------------

def forecast_sales(conn, days: int = 7, history_days: int = 30) -> pd.DataFrame:
    """Forecast daily revenue for the next *days* days.

    Fits a least-squares linear trend over the last *history_days* of daily
    revenue and projects it forward, clamped to non-negative values.  Falls
    back to the historical mean when there is not enough data for a fit.
    """
    daily = daily_revenue(conn)
    today = date.today()
    future_dates = [today + timedelta(days=i) for i in range(1, days + 1)]

    if daily.empty:
        return pd.DataFrame({"date": future_dates, "forecast": [0.0] * days})

    hist = daily.tail(history_days).copy()
    y = hist["revenue"].to_numpy(dtype=float)
    x = np.arange(len(y), dtype=float)

    if len(y) >= 2 and y.std() > 0:
        slope, intercept = np.polyfit(x, y, 1)
        base_x = x[-1]
        preds = [max(0.0, slope * (base_x + k) + intercept) for k in range(1, days + 1)]
    else:
        mean = float(y.mean()) if len(y) else 0.0
        preds = [mean] * days

    return pd.DataFrame({
        "date": future_dates,
        "forecast": [round(p, 2) for p in preds],
    })


# ---------------------------------------------------------------------------
# KPI summary
# ---------------------------------------------------------------------------

def kpi_summary(conn, start_date="", end_date="") -> dict:
    sales = load_sales(conn, start_date, end_date)
    items = load_sales_items(conn, start_date, end_date)

    total_revenue = round(float(sales["total_amount"].sum()), 2) if not sales.empty else 0.0
    n_bills = int(sales["sale_id"].nunique()) if not sales.empty else 0
    avg_bill = round(total_revenue / n_bills, 2) if n_bills else 0.0

    # Stock turnover = units sold / average inventory on hand
    units_sold = int(items["quantity"].sum()) if not items.empty else 0
    avg_stock = conn.execute("SELECT AVG(stock_qty) FROM products").fetchone()[0] or 0
    stock_turnover = round(units_sold / avg_stock, 2) if avg_stock else 0.0

    low_stock = conn.execute(
        "SELECT COUNT(*) FROM products WHERE stock_qty <= reorder_level"
    ).fetchone()[0]

    cat = category_share(conn, start_date, end_date)
    top_cat = cat.iloc[0]["category"] if not cat.empty else "—"
    top_cat_share = float(cat.iloc[0]["share_pct"]) if not cat.empty else 0.0

    return {
        "total_revenue": total_revenue,
        "total_bills": n_bills,
        "average_bill": avg_bill,
        "units_sold": units_sold,
        "stock_turnover": stock_turnover,
        "low_stock_count": low_stock,
        "top_category": top_cat,
        "top_category_share": round(top_cat_share, 2),
    }


# ---------------------------------------------------------------------------
# Chart builders (return base64 PNG data URIs)
# ---------------------------------------------------------------------------

def chart_daily_revenue(conn, start_date="", end_date="") -> str:
    df = daily_revenue(conn, start_date, end_date)
    fig, ax = plt.subplots(figsize=(8, 3.4))
    if df.empty:
        ax.text(0.5, 0.5, "No sales data", ha="center", va="center")
    else:
        ax.plot(df["sale_date"].astype(str), df["revenue"], marker="o",
                color=PALETTE[0], linewidth=2)
        ax.fill_between(range(len(df)), df["revenue"], color=PALETTE[1], alpha=0.2)
        ax.set_xticks(range(len(df)))
        ax.set_xticklabels(df["sale_date"].astype(str), rotation=45, ha="right", fontsize=7)
    ax.set_title("Daily Revenue")
    ax.set_ylabel("Revenue ($)")
    _style(ax)
    fig.tight_layout()
    return _fig_to_uri(fig)


def chart_monthly_revenue(conn, start_date="", end_date="") -> str:
    df = monthly_revenue(conn, start_date, end_date)
    fig, ax = plt.subplots(figsize=(8, 3.4))
    if df.empty:
        ax.text(0.5, 0.5, "No sales data", ha="center", va="center")
    else:
        ax.bar(df["month"], df["revenue"], color=PALETTE[0])
    ax.set_title("Monthly Revenue")
    ax.set_ylabel("Revenue ($)")
    _style(ax)
    fig.tight_layout()
    return _fig_to_uri(fig)


def chart_top_products(conn, start_date="", end_date="", metric="quantity") -> str:
    df = top_products(conn, start_date, end_date, n=10)
    fig, ax = plt.subplots(figsize=(8, 4))
    if df.empty:
        ax.text(0.5, 0.5, "No sales data", ha="center", va="center")
    else:
        d = df.iloc[::-1]  # largest on top
        value_col = "revenue" if metric == "revenue" else "quantity"
        ax.barh(d["product_name"], d[value_col], color=PALETTE[1])
        ax.set_xlabel("Revenue ($)" if metric == "revenue" else "Units sold")
    ax.set_title(f"Top 10 Products by {metric}")
    _style(ax)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return _fig_to_uri(fig)


def chart_category_share(conn, start_date="", end_date="") -> str:
    df = category_share(conn, start_date, end_date)
    fig, ax = plt.subplots(figsize=(6, 4))
    if df.empty:
        ax.text(0.5, 0.5, "No sales data", ha="center", va="center")
    else:
        ax.pie(df["revenue"], labels=df["category"], autopct="%1.1f%%",
               colors=PALETTE, startangle=90,
               wedgeprops={"edgecolor": "white", "linewidth": 1})
        ax.axis("equal")
    ax.set_title("Category Sales Share")
    fig.tight_layout()
    return _fig_to_uri(fig)


def chart_forecast(conn, days: int = 7) -> str:
    df = forecast_sales(conn, days)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    if df.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
    else:
        labels = [d.strftime("%a %m-%d") for d in df["date"]]
        ax.bar(labels, df["forecast"], color=PALETTE[3])
        for i, v in enumerate(df["forecast"]):
            ax.text(i, v, f"${v:,.0f}", ha="center", va="bottom", fontsize=7)
    ax.set_title(f"Forecasted Revenue — Next {days} Days")
    ax.set_ylabel("Revenue ($)")
    _style(ax)
    fig.tight_layout()
    return _fig_to_uri(fig)