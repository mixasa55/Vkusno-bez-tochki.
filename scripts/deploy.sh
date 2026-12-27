#!/bin/sh
# Run in the staging directory containing .env and compose.prod.yaml.
set -eu
tag=$1
mode=$2
who=$3
run=$4
dc() { docker compose -f compose.prod.yaml "$@"; }
mkdir -p docs/runbooks
trap 'rc=$?; echo "- $(date -u +%FT%TZ) $mode $tag by $who exit=$rc $run" >> docs/runbooks/deployment-log.md' EXIT
dc config -q
dc pull
dc up -d --wait db broker cache
if [ "$mode" = deploy ]; then
  dc run --rm --no-deps api alembic upgrade head
  dc run --rm --no-deps api python scripts/seed.py
fi
dc up -d --wait --wait-timeout 60 api worker importer frontend
curl -fsS http://127.0.0.1:8080/api/v1/health
curl -fsS http://127.0.0.1:8080/version | jq -e --arg v "$tag" '.version==$v'

curl -fsS http://127.0.0.1:3001/api/v1/health
