"""Main application blueprint: dashboard, products, billing, reports."""
from __future__ import annotations

from flask import (Blueprint, Response, flash, g, redirect, render_template,
                   request, url_for)
from werkzeug.security import generate_password_hash

from . import alerts, csv_io, models, reports
from .auth import home_url, login_required, role_required
from .database import get_db
from .utils import ValidationError

bp = Blueprint("main", __name__)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@bp.route("/")
def index():
    if g.get("user"):
        return redirect(home_url())
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@role_required("admin")
def dashboard():
    conn = get_db()
    start, end = _range()
    kpis = reports.kpi_summary(conn, start, end)
    daily = reports.daily_revenue(conn, start, end)
    low_stock = models.low_stock_products(conn)
    expiring = models.near_expiry_products(conn, 15)
    expired = models.expired_products(conn)
    return render_template(
        "dashboard.html",
        kpis=kpis, daily=daily.to_dict("records"),
        low_stock=low_stock, expiring=expiring, expired=expired,
        start=start, end=end,
    )


# ---------------------------------------------------------------------------
# Products (admin manages, all logged-in may view)
# ---------------------------------------------------------------------------
@bp.route("/products")
@login_required
def products():
    conn = get_db()
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    low_only = request.args.get("low", "") == "1"
    rows = models.list_products(conn, search, category, low_only)
    return render_template(
        "products.html", products=rows, categories=models.list_categories(conn),
        search=search, category=category, low_only=low_only,
    )


@bp.route("/products/add", methods=["GET", "POST"])
@role_required("admin")
def add_product():
    conn = get_db()
    if request.method == "POST":
        try:
            models.create_product(
                conn,
                name=request.form.get("name", ""),
                category=request.form.get("category", ""),
                unit_price=request.form.get("unit_price", ""),
                stock_qty=request.form.get("stock_qty", ""),
                reorder_level=request.form.get("reorder_level", 0) or 0,
                expiry_date=request.form.get("expiry_date", ""),
                supplier_id=request.form.get("supplier_id") or None,
                barcode=request.form.get("barcode", ""),
            )
            flash("Product added.", "success")
            return redirect(url_for("main.products"))
        except ValidationError as exc:
            flash(str(exc), "danger")
    return render_template("product_form.html", product=None,
                           suppliers=models.list_suppliers(conn))


@bp.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
@role_required("admin")
def edit_product(product_id):
    conn = get_db()
    product = models.get_product(conn, product_id)
    if product is None:
        flash("Product not found.", "danger")
        return redirect(url_for("main.products"))
    if request.method == "POST":
        try:
            models.update_product(
                conn, product_id,
                name=request.form.get("name", ""),
                category=request.form.get("category", ""),
                unit_price=request.form.get("unit_price", ""),
                stock_qty=request.form.get("stock_qty", ""),
                reorder_level=request.form.get("reorder_level", 0) or 0,
                expiry_date=request.form.get("expiry_date", ""),
                supplier_id=request.form.get("supplier_id") or None,
                barcode=request.form.get("barcode", ""),
            )
            flash("Product updated.", "success")
            return redirect(url_for("main.products"))
        except ValidationError as exc:
            flash(str(exc), "danger")
            product = models.get_product(conn, product_id)
    return render_template("product_form.html", product=product,
                           suppliers=models.list_suppliers(conn))


@bp.route("/products/delete/<int:product_id>", methods=["POST"])
@role_required("admin")
def delete_product(product_id):
    conn = get_db()
    models.delete_product(conn, product_id)
    flash("Product deleted.", "info")
    return redirect(url_for("main.products"))


@bp.route("/products/import", methods=["GET", "POST"])
@role_required("admin")
def import_products():
    conn = get_db()
    result = None
    if request.method == "POST":
        file = request.files.get("file")
        if file is None or not file.filename:
            flash("Please choose a CSV file.", "warning")
        else:
            text = file.read().decode("utf-8-sig")
            result = csv_io.import_products_csv(conn, text)
            flash(f"Imported {result['created']} products, "
                  f"skipped {result['skipped']}.", "success")
    return render_template("import.html", result=result)


@bp.route("/products/export.csv")
@role_required("admin")
def export_products():
    return Response(
        csv_io.export_products_csv(get_db()),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=products.csv"},
    )


# ---------------------------------------------------------------------------
# Billing (all logged-in users)
# ---------------------------------------------------------------------------
@bp.route("/billing", methods=["GET", "POST"])
@login_required
def billing():
    conn = get_db()
    if request.method == "POST":
        product_ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")
        discount = request.form.get("discount", 0) or 0
        discount_type = request.form.get("discount_type", "fixed")
        items, errors = [], []
        for pid, qty in zip(product_ids, quantities):
            if not pid:
                continue
            try:
                items.append(models.CartItem(int(pid), qty))
            except (ValueError, TypeError):
                errors.append("Invalid product selection.")
        if not items:
            flash("Add at least one item to the bill.", "warning")
        else:
            try:
                sale_id = models.create_sale(conn, items, g.user["user_id"],
                                             discount=discount,
                                             discount_type=discount_type)
                flash(f"Bill #{sale_id} created successfully.", "success")
                return redirect(url_for("main.receipt", sale_id=sale_id))
            except ValidationError as exc:
                flash(str(exc), "danger")
        for e in errors:
            flash(e, "danger")
    rows = models.list_products(conn)
    return render_template("billing.html", products=rows)


@bp.route("/billing/receipt/<int:sale_id>")
@login_required
def receipt(sale_id):
    conn = get_db()
    sale = models.get_sale(conn, sale_id)
    if sale is None:
        flash("Bill not found.", "danger")
        return redirect(url_for("main.billing"))
    items = models.get_sale_items(conn, sale_id)
    cashier = models.get_user(conn, sale["user_id"])
    return render_template("receipt.html", sale=sale, items=items, cashier=cashier)


@bp.route("/billing/receipt/<int:sale_id>.csv")
@login_required
def receipt_csv(sale_id):
    conn = get_db()
    sale = models.get_sale(conn, sale_id)
    items = models.get_sale_items(conn, sale_id) if sale else []
    lines = ["product,quantity,price,line_total"]
    for it in items:
        lines.append(f'"{it["product_name"]}",{it["quantity"]},'
                     f'{it["price"]:.2f},{it["quantity"] * it["price"]:.2f}')
    if sale:
        lines.append(f"TOTAL,,,,{sale['total_amount']:.2f}")
    return Response(
        "\n".join(lines), mimetype="text/csv",
        headers={"Content-Disposition":
                 f"attachment; filename=bill_{sale_id}.csv"},
    )


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
@bp.route("/reports")
@role_required("admin")
def reports_view():
    conn = get_db()
    start, end = _range()
    metric = request.args.get("metric", "quantity")
    kpis = reports.kpi_summary(conn, start, end)
    top = reports.top_products(conn, start, end)
    monthly = reports.monthly_revenue(conn, start, end)
    slow = reports.slow_moving_products(conn, 30)
    category = reports.category_share(conn, start, end)
    forecast = reports.forecast_sales(conn, 7)
    return render_template(
        "reports.html",
        kpis=kpis, top=top.to_dict("records"),
        monthly=monthly.to_dict("records"),
        slow=slow.to_dict("records"),
        category=category.to_dict("records"),
        forecast=forecast.to_dict("records"),
        chart_daily=reports.chart_daily_revenue(conn, start, end),
        chart_monthly=reports.chart_monthly_revenue(conn, start, end),
        chart_top=reports.chart_top_products(conn, start, end, metric),
        chart_category=reports.chart_category_share(conn, start, end),
        chart_forecast=reports.chart_forecast(conn, 7),
        metric=metric, start=start, end=end,
    )


@bp.route("/reports/export.csv")
@role_required("admin")
def export_sales():
    start, end = _range()
    return Response(
        csv_io.export_sales_csv(get_db(), start, end),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=sales.csv"},
    )


@bp.route("/alerts/send-email", methods=["POST"])
@role_required("admin")
def send_low_stock_alert():
    sent, message = alerts.send_low_stock_email(get_db())
    flash(message, "success" if sent else "warning")
    return redirect(url_for("main.dashboard"))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _range():
    start = request.args.get("start", "").strip()
    end = request.args.get("end", "").strip()
    return start, end