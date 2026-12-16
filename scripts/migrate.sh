#!/usr/bin/env bash
# scripts/migrate.sh — apply database migrations (production deploys).
# DATABASE_URL decides the target; defaults to the demo SQLite file.
set -euo pipefail
cd "$(dirname "$0")/.."

export DATABASE_URL="${DATABASE_URL:-sqlite:///agent.db}"
echo "==> Migrating $DATABASE_URL"
alembic -c alembic.ini upgrade head
echo "==> Migrations applied"
