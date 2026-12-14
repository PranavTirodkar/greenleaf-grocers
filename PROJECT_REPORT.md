# Project Report — GreenLeaf Grocers Inventory & Sales Management System

## 1. Overview

GreenLeaf Grocers tracked stock and sales with paper registers and scattered
spreadsheets, causing stock-outs of fast movers, overstock/expiry losses, billing
errors, and no visibility into what actually sells. This project delivers a single
Flask + SQLite web application that centralises products & stock, automates billing
with automatic stock deduction, raises low-stock/expiry alerts, and provides a
pandas-powered analytics dashboard with charts and CSV import/export.

## 2. Database Design

### 2.1 ER Diagram

```mermaid
erDiagram
    users ||--o{ sales : "records"
    suppliers ||--o{ products : "supplies"
    products ||--o{ sale_items : "appears_in"
    sales ||--o{ sale_items : "contains"

    users {
        int user_id PK
        text username UK
        text password_hash
        text role
    }
    suppliers {
        int supplier_id PK
        text name
        text phone
        text email
    }
    products {
        int product_id PK
        text name
        text category
        real unit_price
        int stock_qty
        int reorder_level
        text expiry_date
        int supplier_id FK
    }
    sales {
        int sale_id PK
        text sale_date
        text sale_time
        int user_id FK
        real total_amount
        real discount
    }
    sale_items {
        int sale_item_id PK
        int sale_id FK
        int product_id FK
        int quantity
        real price
    }
```

### 2.2 Normalisation

All tables are in **3NF**:

* **1NF** — every column is atomic; `sale_items` resolves the many-to-many
  between `sales` and `products`.
* **2NF** — no partial dependencies; each non-key column depends on the whole
  primary key (`sale_items` price/quantity depend on `sale_item_id`).
* **3NF** — no transitive dependencies; e.g. product details live in `products`,
  not duplicated into `sale_items` (only the historical `price` is copied, which
  is intentional to preserve the price at time of sale).

### 2.3 Constraints

* Primary keys on every table; foreign keys `sales.user_id → users`,
  `sale_items.sale_id → sales`, `sale_items.product_id → products`,
  `products.supplier_id → suppliers`.
* `CHECK` constraints: `unit_price ≥ 0`, `stock_qty ≥ 0`, `quantity > 0`,
  `total_amount ≥ 0`, `role IN ('admin','cashier')`.
* `ON DELETE CASCADE` for `sale_items` and `ON DELETE SET NULL` for supplier.
* Indexes on `products(category)`, `products(expiry_date)`, `sales(sale_date)`,
  `sale_items(sale_id)`, `sale_items(product_id)`.

## 3. Methodology

1. **Database layer** (`database.py`) — raw `sqlite3` with `Row` factory,
   `PRAGMA foreign_keys = ON`, schema auto-created on first run.
2. **Models / data access** (`models.py`) — all queries and, crucially, the
   billing transaction which validates every line against live stock, computes
   totals/discount, inserts `sales` + `sale_items`, and decrements stock inside a
   single transaction with rollback on any error.
3. **Auth** (`auth.py`) — werkzeug password hashing, session-based login,
   `login_required` / `role_required` decorators.
4. **Routes** (`routes.py`) — dashboard, product CRUD + CSV, billing + receipt,
   reports.
5. **Analytics** (`reports.py`) — pandas for daily/monthly revenue, top-10,
   category share, slow-moving items and KPIs; matplotlib (Agg backend) renders
   charts as base64 PNG data URIs embedded directly in templates.
6. **Validation** (`utils.py`) — reusable validators raise `ValidationError` with
   friendly messages; routes catch and flash them.

## 4. Validation & Error Handling

* Negative / non-integer quantities and prices rejected.
* Invalid dates rejected (`YYYY-MM-DD` enforced).
* Selling more than available stock rejected; the whole bill rolls back.
* Discount cannot exceed subtotal; empty bills rejected.
* CSV import reports per-line errors and skips bad rows instead of crashing.

## 5. Test Report

Command: `python -m pytest -q` → **43 passed** (separate temp DB per test).

| File | Tests | Coverage |
|------|-------|----------|
| `test_billing.py` | 12 | stock deduction, multi-item totals, fixed & percent discount, over-100%/over-subtotal rejection, oversell/negative/zero/empty rejection, rollback |
| `test_auth.py` | 8 | login success/failure, logout, route protection, cashier vs admin access |
| `test_products.py` | 14 | CRUD, price/stock/date validation (incl. zero price), search, low-stock filter, CSV import/export, expiry + expired detection, barcode lookup + duplicate rejection |
| `test_reports.py` | 9 | daily/monthly revenue, top products, category share = 100%, KPIs, slow-moving, chart output, 7-day forecast |

## 6. Challenges & Solutions

* **Atomic stock updates** — a naive per-item update could leave partial writes;
  solved with a single transaction and up-front validation of all lines.
* **Head-less charting** — matplotlib needs a non-interactive backend on a server;
  used the `Agg` backend and embedded PNGs as data URIs (no static-file wiring).
* **Historical price integrity** — copying `price` into `sale_items` keeps old
  bills correct even if a product's price later changes.
* **Role separation** — cashier must bill but not manage products; enforced by
  `role_required("admin")` on product-mutating routes.

## 7. Learnings

* Modelling sales as header + line items (3NF) makes reporting and stock
  reconciliation far simpler than a flat sheet.
* Pushing validation into small pure functions keeps routes thin and makes the
  logic trivially unit-testable.
* A seeded, realistic dataset (random but reproducible) is essential to validate
  charts and reports before demoing.

## 8. Future / Bonus Work

Implemented bonus features: 7-day sales forecasting (least-squares trend on daily
revenue), barcode input (product barcode column + scan-to-add on billing), low-stock
email alerts (SMTP, with graceful preview when unconfigured), and Docker deployment
(`Dockerfile`, `docker-compose.yml`, `entrypoint.sh`).