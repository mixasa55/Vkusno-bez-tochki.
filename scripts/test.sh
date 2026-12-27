#!/bin/sh
# Use a unique project, never the developer's default volumes.
set -eu
project="recipes-test-$$-$(date +%s)"
dc() { docker compose -f compose.test.yaml -p "$project" "$@"; }
trap 'dc down -v' EXIT
dc up -d --wait --wait-timeout 120
export DATABASE_URL="postgresql://recipes:recipes@$(dc port db 5432)/recipes_test"
export TEST_DATABASE_URL="$DATABASE_URL"
export TEST_BROKER_URL="amqp://recipes:recipes@$(dc port broker 5672)/"
export TEST_CACHE_URL="redis://$(dc port cache 6379)/0"
uv sync --frozen
uv run alembic upgrade head
uv run python scripts/seed.py
uv run python scripts/openapi.py --check
uv run python scripts/boundary.py
uv run pytest --cov=src/recipes --cov-branch --cov-report=term-missing --cov-fail-under=70
