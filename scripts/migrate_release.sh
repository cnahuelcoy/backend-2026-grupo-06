#!/bin/sh
# Run once against the target PostgreSQL database before rolling out the image.
set -eu
case "${DATABASE_URL:-}" in
    postgresql://*|postgresql+psycopg://*) ;;
    *) echo "Set DATABASE_URL to the target PostgreSQL database." >&2; exit 1 ;;
esac
cd /app
.venv/bin/alembic current
.venv/bin/alembic upgrade 0004
.venv/bin/alembic current --check-heads
.venv/bin/alembic check
