"""Generate a realistic sample dataset.

Creates users, suppliers, 60+ products and 600+ sales spread over the last
~4 months.  Safe to re-run: it wipes the tables first.

Usage:
    python seed_data.py [path-to-sqlite-db]
"""
from __future__ import annotations

import random
import sys
from datetime import date, timedelta

from faker import Faker

from greenleaf import models
from greenleaf.database import (DEFAULT_DB_PATH, connect, ensure_default_users,
                                init_db, resolve_db_path)

SEED = 20240101
random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

CATEGORIES = {
    "Produce": ["Bananas", "Red Apples", "Tomatoes", "Lettuce", "Carrots",
                "Potatoes", "Onions", "Spinach", "Broccoli", "Cucumbers"],
    "Dairy": ["Whole Milk", "Cheddar Cheese", "Greek Yogurt", "Butter",
              "Cream Cheese", "Eggs (dozen)"],
    "Bakery": ["Sourdough Bread", "Bagels", "Croissants", "Tortillas",
               "Burger Buns", "Muffins"],
    "Beverages": ["Orange Juice", "Cola 2L", "Sparkling Water", "Cold Brew",
                  "Green Tea", "Apple Juice"],
    "Snacks": ["Potato Chips", "Trail Mix", "Granola Bars", "Popcorn",
               "Chocolate Bar", "Cookies"],
    "Pantry": ["Pasta", "Basmati Rice", "Olive Oil", "Canned Beans",
               "Peanut Butter", "Cereal", "Flour", "Sugar"],
    "Frozen": ["Frozen Pizza", "Ice Cream", "Frozen Berries", "Fish Fingers",
               "Frozen Peas"],
    "Household": ["Dish Soap", "Paper Towels", "Laundry Detergent",
                  "Trash Bags", "Hand Soap"],
}

EXPIRY_CATEGORIES = {"Produce", "Dairy", "Bakery", "Frozen"}


def _expiry_for(category: str) -> str:
    today = date.today()
    if category in EXPIRY_CATEGORIES:
        days = random.randint(-3, 20)  # some already expired, some near
    else:
        days = random.randint(120, 720)
    return (today + timedelta(days=days)).isoformat()


def seed(db_path: str | None = None) -> None:
    db_path = resolve_db_path(db_path)
    conn = connect(db_path)
    init_db(conn)

    # Clean slate
    for table in ("sale_items", "sales", "products", "suppliers", "users"):
        conn.execute(f"DELETE FROM {table}")
    conn.commit()

    # Users (idempotent, werkzeug-hashed) — same accounts the app auto-creates.
    ensure_default_users(conn)
    admin_id = models.get_user_by_username(conn, "admin")["user_id"]
    cashier_id = models.get_user_by_username(conn, "cashier")["user_id"]

    # Suppliers
    supplier_ids = []
    for _ in range(6):
        supplier_ids.append(models.create_supplier(
            conn, fake.company(),
            phone=fake.numerify("###-###-####"),
            email=fake.email(),
        ))

    # Products
    product_rows = []
    for category, names in CATEGORIES.items():
        for name in names:
            base = round(random.uniform(1.2, 12.5), 2)
            stock = random.randint(0, 400)
            reorder = random.randint(10, 40)
            expiry = _expiry_for(category)
            pid = models.create_product(
                conn, name=name, category=category, unit_price=base,
                stock_qty=stock, reorder_level=reorder, expiry_date=expiry,
                supplier_id=random.choice(supplier_ids),
            )
            product_rows.append({"id": pid, "price": base, "stock": stock})
    print(f"  products: {len(product_rows)}")

    # Sales over the last ~120 days
    today = date.today()
    total_sales = 0
    for _ in range(650):
        sale_date = today - timedelta(days=random.randint(0, 120))
        sale_time = f"{random.randint(8,20):02d}:{random.randint(0,59):02d}:00"
        user_id = random.choice([admin_id, cashier_id] * 3 + [cashier_id])
        n_items = random.randint(1, 5)
        chosen = random.sample(product_rows, k=min(n_items, len(product_rows)))
        # Build items, clamping quantity to remaining stock
        items, subtotal = [], 0.0
        for p in chosen:
            if p["stock"] <= 0:
                continue
            qty = min(random.randint(1, 6), p["stock"])
            p["stock"] -= qty
            items.append(models.CartItem(p["id"], qty))
            subtotal += p["price"] * qty
        if not items:
            continue
        discount = round(random.choice([0, 0, 0, 0.5, 1.0, 2.0]), 2)
        if discount > subtotal:
            discount = 0.0
        models.create_sale(conn, items, user_id, discount=discount,
                           sale_date=sale_date.isoformat(), sale_time=sale_time)
        total_sales += 1

    conn.commit()
    n_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    n_sales = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    conn.close()
    print(f"Seeded {n_products} products and {n_sales} sales into {db_path}")
    print("Login -> admin / admin123   |   cashier / cashier123")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB_PATH
    seed(path)