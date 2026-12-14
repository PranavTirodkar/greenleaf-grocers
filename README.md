# 🌿 GreenLeaf Grocers — Inventory & Sales Management System

A Flask + SQLite web application for small/medium grocery retailers to manage
products, stock, billing and sales analytics in one place. Includes role-based
login (admin / cashier), automatic stock deduction, low-stock & expiry alerts,
CSV import/export, and an analytics dashboard with charts (pandas + matplotlib).

![Daily Revenue](screenshots/daily_revenue.png)

---

## ✨ Features

| Area | Capabilities |
|------|--------------|
| **Auth & roles** | Session login with hashed passwords (werkzeug). Admin manages products & views reports; cashier can only bill. |
| **Products** | Add / edit / delete / search, filter by category, low-stock filter, CSV import & export. |
| **Billing** | Multi-item bills, optional **fixed or percentage** discount (validated so total never negative), automatic total, **atomic stock deduction**, printable receipt, CSV download. |
| **Alerts** | Low-stock (at/below reorder level), near-expiry (≤ 15 days) and **already-expired** items flagged on the dashboard. |
| **Analytics** | Daily & monthly revenue, top-10 products (revenue & quantity), category share (revenue % + quantity %), slow-moving items, and 6 KPIs. |
| **Validation** | Rejects negative/zero quantities, invalid dates, overselling and excessive discounts — never crashes on bad input. |
| **Reports export** | Sales & product reports downloadable as CSV; date-range selector; revenue/quantity chart toggle. |
| **Bonus: Forecast** | 🔮 7-day sales forecast (least-squares trend on daily revenue) with chart + table. |
| **Bonus: Barcode** | Barcode column per product + scan/enter-to-add on the billing page. |
| **Bonus: Email alerts** | ✉️ One-click low-stock email (SMTP) from the dashboard. |
| **Bonus: Docker** | `Dockerfile` + `docker-compose.yml` for one-command deploy. |

### KPIs tracked
Total Revenue · Average Bill Value · Stock Turnover · Low-Stock Items Count ·
Top Category Share (%) · Units Sold · Bills.

---

## 🗂 Project Structure

```
.
├── app.py                  # root entry point (python app.py) — also WSGI `app`
├── run.py                  # dev entry point (python run.py)
├── seed_data.py            # generates 50+ products & 600+ sales
├── requirements.txt
├── Dockerfile              # bonus: container image
├── docker-compose.yml      # bonus: one-command deploy
├── entrypoint.sh           # seeds if empty, then runs gunicorn
├── greenleaf/
│   ├── app.py              # application factory
│   ├── database.py         # sqlite3 connection + schema + migrations
│   ├── models.py           # data-access + billing/validation logic
│   ├── auth.py             # login, roles, decorators
│   ├── routes.py           # dashboard / products / billing / reports
│   ├── reports.py          # pandas analytics, forecast + matplotlib charts
│   ├── alerts.py           # bonus: low-stock email (SMTP)
│   ├── csv_io.py           # CSV import / export
│   ├── utils.py            # validation & formatting helpers
│   └── templates/          # Jinja2 templates (base, dashboard, …)
├── tests/                  # pytest suite (separate temp DB)
└── screenshots/            # chart images used in this README
```

---

## 🚀 Setup

> Requires **Python 3.10+**.

```powershell
# 1. (optional) create a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. install dependencies
pip install -r requirements.txt

# 3. generate the sample dataset (50+ products, 600+ sales)
#    writes to greenleaf.sqlite3 in the project root (the same file the app uses)
python seed_data.py

# 4. run the app
python app.py
# open http://127.0.0.1:5000
```

> The database path is resolved once in `greenleaf/database.py`
> (`DEFAULT_DB_PATH`, an absolute path in the project root), so the app and
> `seed_data.py` always use the **same** SQLite file. The app also auto-creates
> the schema and the `admin` / `cashier` accounts on first run, so login works
> even before seeding.

### Demo accounts

| Role | Username | Password | Access |
|------|----------|----------|--------|
| Admin | `admin` | `admin123` | Products, billing, alerts, reports, CSV import/export |
| Cashier | `cashier` | `cashier123` | Billing + product/stock view only |

---

## 🧪 Tests

A separate temporary SQLite database is created per test (never touches live data).

```powershell
python -m pytest -q
```

**Result: `43 passed`** — covering billing/stock-deduction/validation (incl. fixed & percent discounts), auth & roles,
product CRUD + CSV import/export, barcode lookup, the analytics/forecast layer. See `PROJECT_REPORT.md`
for the full test report.

---

## 🐳 Docker deployment (bonus)

```bash
docker compose up --build
# open http://127.0.0.1:5000
```

The SQLite DB lives on the `greenleaf_data` volume (`/data/greenleaf.sqlite3`) and is
seeded automatically on first start only. Optional SMTP env vars enable low-stock email:

```bash
SMTP_HOST=smtp.example.com SMTP_USER=alerts@example.com \
SMTP_PASSWORD=secret ALERT_EMAIL_TO=owner@example.com docker compose up --build
```

---

## 🎁 Bonus features

- **7-day sales forecast** — Reports page shows a forecasted revenue chart + table
  (least-squares trend over the last 30 days of daily revenue).
- **Barcode input** — add a barcode when creating/editing a product; on the Billing
  page, scan/type a barcode and press **Enter** to add that item instantly.
- **Low-stock email alert** — the dashboard's **✉️ Email alert** button emails the
  current low-stock list via SMTP (configure the `SMTP_*` / `ALERT_EMAIL_*` env vars;
  otherwise it shows a preview of the email instead of sending).
- **Docker** — `Dockerfile`, `docker-compose.yml`, `entrypoint.sh`.

---

## 📊 Dashboard & Report Screenshots

| Daily / Monthly Revenue | Top Products |
|-------------------------|--------------|
| ![](screenshots/daily_revenue.png) | ![](screenshots/top_products.png) |

| Monthly Revenue | Category Share |
|-----------------|----------------|
| ![](screenshots/monthly_revenue.png) | ![](screenshots/category_share.png) |

---

## 🧭 Typical Workflow

1. **Admin** logs in → adds/edits products, imports a CSV, watches low-stock & expiry alerts.
2. **Cashier** logs in → creates a bill; stock is deducted automatically and a receipt is printed/downloaded.
3. **Admin** opens **Reports**, picks a date range, toggles revenue/quantity, exports CSV.

See `PROJECT_REPORT.md` for database design, challenges and learnings.