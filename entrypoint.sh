#!/bin/sh
# Seed the database only when it is empty, then start the server.
set -e

python - <<'PY'
from greenleaf.database import connect
conn = connect()
try:
    count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
finally:
    conn.close()
if count == 0:
    print("Empty database detected — seeding sample data...")
    import seed_data
    seed_data.seed()
else:
    print(f"Database already has {count} products — skipping seed.")
PY

exec gunicorn --bind 0.0.0.0:5000 --workers 2 --timeout 120 app:app