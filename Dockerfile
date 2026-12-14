# GreenLeaf Grocers — Inventory & Sales Management System
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application.
COPY . .

# Persist the SQLite database on a mounted volume.
ENV GREENLEAF_DB=/data/greenleaf.sqlite3
RUN mkdir -p /data

EXPOSE 5000

# Seed the database on first start (only if empty), then serve with gunicorn.
CMD ["sh", "entrypoint.sh"]