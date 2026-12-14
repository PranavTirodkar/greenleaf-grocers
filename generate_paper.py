"""Generate the GreenLeaf Grocers research paper as a PDF (IEEE-style)."""
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

OUT = "research_paper/GreenLeaf_Grocers_Research_Paper.pdf"

styles = getSampleStyleSheet()
title = ParagraphStyle("t", parent=styles["Title"], fontSize=20, leading=24,
                       alignment=TA_CENTER, spaceAfter=6)
author = ParagraphStyle("a", parent=styles["Normal"], fontSize=12, leading=15,
                        alignment=TA_CENTER, spaceAfter=2)
affil = ParagraphStyle("af", parent=styles["Normal"], fontSize=10, leading=13,
                       alignment=TA_CENTER, textColor=colors.HexColor("#555555"),
                       spaceAfter=10)
h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=13, leading=16,
                    spaceBefore=14, spaceAfter=6, textColor=colors.HexColor("#1b5e20"))
h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11, leading=14,
                    spaceBefore=10, spaceAfter=4)
body = ParagraphStyle("b", parent=styles["Normal"], fontSize=10, leading=14.5,
                      alignment=TA_JUSTIFY, spaceAfter=6)
bodyc = ParagraphStyle("bc", parent=body, alignment=TA_CENTER)
bullet = ParagraphStyle("bul", parent=body, leftIndent=18, bulletIndent=6)
cap = ParagraphStyle("cap", parent=body, alignment=TA_CENTER, fontSize=9,
                     textColor=colors.HexColor("#444444"), spaceBefore=4, spaceAfter=10)

story = []

# ---------------------------------------------------------------------------
story.append(Paragraph("GreenLeaf Grocers: An Integrated Inventory and Sales "
                       "Management System with Analytics Dashboard", title))
story.append(Paragraph("Pranav Tirodkar", author))
story.append(Paragraph("Department of Computer Science<br/>"
                       "GreenLeaf Grocers Inventory &amp; Sales Management Project", affil))
story.append(Spacer(1, 6))

hdr = Table([[Paragraph("<b>Abstract</b>", body)]])
hdr.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e8f5e9")),
                         ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#2e7d32")),
                         ("LEFTPADDING", (0, 0), (-1, -1), 10),
                         ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                         ("TOPPADDING", (0, 0), (-1, -1), 8),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
story.append(hdr)
story.append(Spacer(1, 4))
story.append(Paragraph(
    "Small and mid-sized grocery retailers commonly track stock and sales using paper "
    "registers or scattered spreadsheets. This fragmented approach leads to stock-outs of "
    "fast-moving products, overstocking and expiry losses on slow-moving products, billing "
    "errors, and an absence of timely sales intelligence for purchasing decisions. This paper "
    "presents <b>GreenLeaf Grocers</b>, a web-based Inventory &amp; Sales Management System built "
    "with Flask and SQLite that centralises product and supplier data, automates billing with "
    "atomic stock deduction, and provides an analytics dashboard powered by pandas and "
    "matplotlib. The system enforces role-based access control (administrator and cashier), "
    "validates all inputs to prevent negative quantities, overselling, and invalid dates, and "
    "raises low-stock and expiry alerts. A reproducible seeded dataset of 52 products and 618 "
    "sales records over four months supports evaluation. The implementation is validated by 43 "
    "automated tests covering billing logic, stock deduction, authentication, product "
    "management, CSV import/export, barcode handling, and analytics. Bonus capabilities include "
    "a 7-day linear-trend sales forecast, barcode scan-to-add billing, SMTP low-stock email "
    "alerts, and one-command Docker deployment. Results demonstrate that a lightweight, "
    "single-file database application can deliver the operational visibility and billing "
    "accuracy that small retailers need, without enterprise software cost.", body))
story.append(Paragraph(
    "<b>Keywords:</b> inventory management; sales analytics; Flask; SQLite; pandas; "
    "point of sale; retail informatics; stock turnover", body))

# ---------------------------------------------------------------------------
story.append(Paragraph("I. Introduction", h1))
story.append(Paragraph(
    "Retail grocery stores operate on thin margins and high product churn. Accurate, "
    "up-to-the-minute knowledge of what is in stock, what is selling, and what is about to "
    "expire is essential for profitability. Yet many small and mid-sized stores still rely on "
    "paper registers or disconnected spreadsheets. The consequences are well documented in "
    "practice: fast-moving goods stock out because reordering is triggered too late, "
    "slow-moving perishables expire unsold, billing is error-prone, and owners have no quick "
    "view of daily sales or of which products earn the most. GreenLeaf Grocers, a representative "
    "small retailer, experienced all of these problems.", body))
story.append(Paragraph(
    "This paper describes a single web application that addresses the root causes: a central "
    "database of products and stock, automatic stock updates after every sale, low-stock and "
    "near-expiry alerts, and sales summaries by day, month, and category. The objectives are to "
    "(1) build a working web application for product, stock, and sales management; (2) automate "
    "billing and stock deduction; and (3) generate sales and inventory reports that support "
    "purchasing decisions. Section II reviews related approaches. Section III presents the system "
    "architecture. Section IV details the database design. Section V describes the methodology "
    "and modules. Section VI reports evaluation results. Section VII discusses limitations and "
    "future work, and Section VIII concludes.", body))

story.append(Paragraph("II. Related Work and Background", h1))
story.append(Paragraph(
    "Inventory management systems range from enterprise resource planning (ERP) suites to "
    "general-purpose spreadsheet templates. ERP platforms offer deep functionality but are "
    "costly and complex for a single-store grocer. Desktop point-of-sale (POS) packages solve "
    "billing but often lack integrated analytics and are tied to a single workstation. Cloud "
    "retail platforms provide rich dashboards but introduce subscription cost and connectivity "
    "dependency. A lightweight, self-hostable web application fills the gap: it runs on modest "
    "hardware, requires no per-seat fees, and can be deployed locally or in a container. "
    "Technologies such as Flask (microframework), SQLite (embedded relational database), pandas "
    "(in-memory analytics), and matplotlib (charting) make it feasible to build such a system "
    "with a small codebase while retaining transactional integrity and extensibility.", body))

story.append(Paragraph("III. System Architecture", h1))
story.append(Paragraph(
    "GreenLeaf Grocers follows a layered Model-View-Controller-style organisation (Table I). "
    "The presentation layer consists of server-rendered Jinja2 templates with inline CSS for a "
    "clean, responsive interface. The application layer is a Flask application factory exposing "
    "blueprints for authentication and for the main features. The data-access layer encapsulates "
    "all SQL in a models module, so business rules such as stock validation live in one place. "
    "An analytics layer uses pandas for aggregations and matplotlib (Agg backend) to render "
    "charts as embedded images. Persistence is provided by SQLite with foreign keys enabled. "
    "Cross-cutting concerns—password hashing, input validation, CSV import/export, database "
    "path resolution, and idempotent default-user seeding—are centralised in dedicated modules.", body))

arch = Table([
    [Paragraph("<b>Layer</b>", body), Paragraph("<b>Components</b>", body),
     Paragraph("<b>Responsibility</b>", body)],
    [Paragraph("Presentation", body), Paragraph("Jinja2 templates (base, dashboard, products, billing, reports)", body),
     Paragraph("Role-aware UI; forms; charts; receipts", body)],
    [Paragraph("Application", body), Paragraph("routes.py, auth.py (blueprints, decorators)", body),
     Paragraph("HTTP handling; session login; RBAC enforcement", body)],
    [Paragraph("Domain / Data-access", body), Paragraph("models.py", body),
     Paragraph("Queries; billing transaction; stock validation", body)],
    [Paragraph("Analytics", body), Paragraph("reports.py, alerts.py", body),
     Paragraph("pandas KPIs; matplotlib charts; forecast; email alerts", body)],
    [Paragraph("Persistence", body), Paragraph("database.py (sqlite3), csv_io.py", body),
     Paragraph("Schema, migrations, path resolution; CSV I/O", body)],
], colWidths=[1.2 * inch, 2.4 * inch, 2.6 * inch])
arch.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2e7d32")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bdbdbd")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f8e9")]),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
]))
story.append(arch)
story.append(Paragraph("Table I. Layered architecture of GreenLeaf Grocers.", cap))

story.append(Paragraph("IV. Database Design", h1))
story.append(Paragraph(
    "The schema comprises five normalised tables (users, suppliers, products, sales, and "
    "sale_items) with primary keys, foreign keys, CHECK constraints, and indexes (Table II). "
    "The design is in Third Normal Form: every column is atomic (1NF); non-key attributes "
    "depend on the whole primary key (2NF); and there are no transitive dependencies (3NF). "
    "Product details are stored once in products; sale_items copies only the unit price at the "
    "time of sale (price), preserving historical bill integrity even if a price later changes. "
    "The many-to-many relationship between sales and products is resolved through sale_items, "
    "whose quantity and price are constrained to be positive. Referential integrity is enforced "
    "with PRAGMA foreign_keys = ON, ON DELETE CASCADE for sale_items, and ON DELETE SET NULL for "
    "a product's supplier. A lightweight migration adds an optional UNIQUE barcode column to "
    "existing databases.", body))

db = Table([
    [Paragraph("<b>Table</b>", body), Paragraph("<b>Key Columns</b>", body),
     Paragraph("<b>Constraints</b>", body)],
    [Paragraph("users", body), Paragraph("user_id, username, password_hash, role", body),
     Paragraph("username UNIQUE; role in {admin, cashier}", body)],
    [Paragraph("suppliers", body), Paragraph("supplier_id, name, phone, email", body),
     Paragraph("name NOT NULL", body)],
    [Paragraph("products", body), Paragraph("product_id, name, category, unit_price, stock_qty, reorder_level, expiry_date, barcode, supplier_id", body),
     Paragraph("unit_price &gt; 0; stock_qty &ge; 0; FK to suppliers", body)],
    [Paragraph("sales", body), Paragraph("sale_id, sale_date, sale_time, user_id, total_amount, discount", body),
     Paragraph("total_amount &ge; 0; FK to users", body)],
    [Paragraph("sale_items", body), Paragraph("sale_item_id, sale_id, product_id, quantity, price", body),
     Paragraph("quantity &gt; 0; price &ge; 0; FKs to sales &amp; products", body)],
], colWidths=[1.1 * inch, 2.9 * inch, 2.2 * inch])
db.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2e7d32")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bdbdbd")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f8e9")]),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
]))
story.append(db)
story.append(Paragraph("Table II. Database schema and constraints.", cap))

story.append(Paragraph("V. Methodology and Implementation", h1))
story.append(Paragraph("A. Authentication and Role-Based Access Control", h2))
story.append(Paragraph(
    "Passwords are hashed with werkzeug.security.generate_password_hash and verified with "
    "check_password_hash; the submitted username is stripped of surrounding whitespace. Login "
    "is session-based. Two decorators guard routes: login_required redirects unauthenticated "
    "users to the login page, and role_required(*roles) restricts functionality. Administrators "
    "manage products, view alerts and reports, and export data. Cashiers are limited to billing "
    "and to viewing products/stock needed to create bills; attempts to reach admin-only routes "
    "redirect to the cashier's billing home with a clear message. The database path is resolved "
    "once, as an absolute path relative to the project root, guaranteeing that the application "
    "and the seed script use the same SQLite file regardless of launch directory. Default "
    "accounts (admin/admin123 and cashier/cashier123) are created idempotently on startup and "
    "are displayed on the login page for demonstration.", body))
story.append(Paragraph("B. Product Management", h2))
story.append(Paragraph(
    "Administrators can add, edit, delete, search (by name or category), and filter products "
    "by category or low-stock status. Products carry name, category, unit price, stock quantity, "
    "reorder level, expiry date, optional barcode, and optional supplier. CSV import validates "
    "each row and returns a summary of created versus skipped rows with per-line errors, never "
    "crashing on malformed input. Products can be exported to CSV.", body))
story.append(Paragraph("C. Billing Workflow", h2))
story.append(Paragraph(
    "A bill consists of one or more line items (product, quantity) and an optional discount that "
    "is either a fixed amount or a percentage (0-100), validated so the total never goes negative. "
    "create_sale validates every line against live stock before writing: quantities must be "
    "positive, products must exist, requested quantity must not exceed available stock, and the "
    "discount must not exceed the subtotal. On success it inserts the sales header and its "
    "sale_items and decrements stock_qty inside a single transaction, rolling back entirely on "
    "any failure. A printable receipt and a downloadable CSV bill are provided. The billing page "
    "also supports barcode scan-to-add: typing or scanning a barcode and pressing Enter adds "
    "that product instantly.", body))
story.append(Paragraph("D. Alerts", h2))
story.append(Paragraph(
    "Three alert classes are computed: low-stock items (stock_qty &lt;= reorder_level), "
    "near-expiry items (expiry within the next 15 days), and already-expired items, which are "
    "flagged distinctly on the dashboard. An optional SMTP email alert summarises the low-stock "
    "list for the owner; when SMTP is unconfigured it returns an email preview instead of failing.", body))
story.append(Paragraph("E. Analytics, KPIs, and Forecasting", h2))
story.append(Paragraph(
    "The analytics layer loads sales with pandas over a selectable date range and computes daily "
    "and monthly revenue (with bill counts), the top-10 selling products by quantity and revenue, "
    "category-wise sales share (revenue and quantity percentages), and slow-moving products "
    "(at most two units sold in the last 30 days). Six key performance indicators are reported: "
    "total revenue, number of bills, average bill value (revenue / bills), units sold, stock "
    "turnover (units sold / average inventory), low-stock count, and top-category share. Charts "
    "include daily and monthly revenue, top products (switchable between quantity and revenue), "
    "and a category-share pie. A bonus 7-day forecast fits a least-squares linear trend to the "
    "last 30 days of daily revenue and projects it forward, clamped to non-negative values. All "
    "reports can be exported to CSV.", body))

# figures
try:
    story.append(KeepTogether([Image("screenshots/daily_revenue.png", width=5.6 * inch, height=2.39 * inch),
                               Paragraph("Fig. 1. Daily revenue trend over the seeded four-month period.", cap)]))
    story.append(KeepTogether([Image("screenshots/top_products.png", width=5.6 * inch, height=2.8 * inch),
                               Paragraph("Fig. 2. Top 10 products by units sold.", cap)]))
    story.append(KeepTogether([Image("screenshots/category_share.png", width=4.2 * inch, height=2.8 * inch),
                               Paragraph("Fig. 3. Category-wise revenue share.", cap)]))
except Exception:
    pass

story.append(Paragraph("VI. Evaluation", h1))
story.append(Paragraph(
    "A reproducible seed script (Python random and Faker, fixed seed) generates 52 products "
    "across eight grocery categories, six suppliers, the two default users, and 618 sales with "
    "line items spread over approximately four months, deducting stock so quantities remain "
    "consistent. Correctness is assessed with a pytest suite of 43 tests run against a fresh "
    "temporary database per test, never touching live data (Table III). Tests cover valid and "
    "invalid login and role enforcement; product creation, update, search, and deletion; "
    "multi-item billing, fixed and percentage discounts, and automatic stock deduction; rejection "
    "of insufficient stock, negative or zero quantities, invalid dates, and zero price; low-stock, "
    "15-day expiry, and already-expired detection; barcode creation, lookup, and duplicate "
    "rejection; pandas analytics and KPI calculations; and CSV import/export. All 43 tests pass. "
    "An end-to-end smoke check confirms that administrators reach all pages with embedded charts, "
    "that cashiers are redirected from admin-only routes to billing, that percentage discounts "
    "bill correctly, and that the login page displays correct redirects per role.", body))

ev = Table([
    [Paragraph("<b>Test Module</b>", body), Paragraph("<b>Tests</b>", body),
     Paragraph("<b>Coverage</b>", body)],
    [Paragraph("test_billing.py", body), Paragraph("12", body),
     Paragraph("Stock deduction, totals, fixed/percent discount, oversell &amp; validation, rollback", body)],
    [Paragraph("test_auth.py", body), Paragraph("8", body),
     Paragraph("Login success/failure, logout, route protection, RBAC", body)],
    [Paragraph("test_products.py", body), Paragraph("14", body),
     Paragraph("CRUD, price/stock/date validation, search, CSV I/O, expiry/expired, barcode", body)],
    [Paragraph("test_reports.py", body), Paragraph("9", body),
     Paragraph("Daily/monthly revenue, top products, category share, KPIs, slow-moving, forecast", body)],
    [Paragraph("<b>Total</b>", body), Paragraph("<b>43</b>", body),
     Paragraph("<b>All passing</b>", body)],
], colWidths=[1.6 * inch, 0.8 * inch, 3.8 * inch])
ev.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2e7d32")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bdbdbd")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f1f8e9")]),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
]))
story.append(ev)
story.append(Paragraph("Table III. Test suite summary (43 tests, all passing).", cap))

story.append(Paragraph("VII. Discussion and Future Work", h1))
story.append(Paragraph(
    "The principal engineering challenges were transactional integrity and path consistency. "
    "Deducting stock across multiple line items must be all-or-nothing; validating every line "
    "up front and writing within one transaction with rollback solves this. A subtler bug—a "
    "login failure—traced to the application and the seed script resolving different SQLite "
    "files (instance directory versus project root). Centralising path resolution as an absolute, "
    "project-root-based path and auto-seeding default users removed the failure mode entirely. "
    "Copying the sale-time price into sale_items preserves historical accuracy. Limitations "
    "include a single-store, single-database scope; server-rendered charts rather than "
    "interactive ones; and a linear forecast that assumes a stable trend. Future work includes a "
    "restock/purchase-order workflow, returns and refunds that restock items, PDF receipts, "
    "interactive Plotly charts, Holt-Winters or Prophet forecasting with confidence bands, a "
    "manager role, a multi-store transfer model, a REST API for mobile cashiers, and a nightly "
    "email digest. Continuous integration running the test suite on every push is also planned.", body))

story.append(Paragraph("VIII. Conclusion", h1))
story.append(Paragraph(
    "GreenLeaf Grocers demonstrates that a modest Flask + SQLite application—carefully "
    "normalised, transactionally sound, and thoroughly tested—can give a small retailer central "
    "control of products and stock, fast and accurate billing, proactive low-stock and expiry "
    "alerts, and decision-grade sales analytics. The system converts the owner's previously "
    "invisible operations into a single dashboard: what is selling, what is earning, what to "
    "reorder, and what will expire. Bonus capabilities (forecasting, barcode billing, email "
    "alerts, Docker deployment) show a clear path from a student project to a deployable "
    "product. All source code, tests, documentation, and this paper are available in the project "
    "repository.", body))

story.append(Paragraph("References", h1))
refs = [
    "[1] Flask Documentation, Pallets Projects. https://flask.palletsprojects.com/",
    "[2] SQLite Documentation. https://www.sqlite.org/docs.html",
    "[3] pandas: Python Data Analysis Library. https://pandas.pydata.org/",
    "[4] Matplotlib: Visualization with Python. https://matplotlib.org/",
    "[5] Werkzeug Security: Password Hashing Utilities. https://werkzeug.palletsprojects.com/",
    "[6] pytest: Python Testing Framework. https://docs.pytest.org/",
    "[7] Ramirez, T., et al. FastAPI / modern web frameworks (background).",
    "[8] Codd, E. F. A Relational Model of Data for Large Shared Data Banks. "
    "Communications of the ACM, 13(6), 1970.",
    "[9] Date, C. J. An Introduction to Database Systems. Addison-Wesley.",
    "[10] Hyndman, R. J., &amp; Athanasopoulos, G. Forecasting: Principles and Practice. OTexts.",
]
for r in refs:
    story.append(Paragraph(r, ParagraphStyle("ref", parent=body, leftIndent=16,
                                             firstLineIndent=-16, spaceAfter=3)))
story.append(Spacer(1, 10))
story.append(Paragraph(
    "<b>Source code:</b> https://github.com/PranavTirodkar/greenleaf-grocers", bodyc))

doc = SimpleDocTemplate(OUT, pagesize=LETTER,
                        leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                        topMargin=0.8 * inch, bottomMargin=0.8 * inch,
                        title="GreenLeaf Grocers - Research Paper",
                        author="Pranav Tirodkar")
doc.build(story)
print("Wrote", OUT)