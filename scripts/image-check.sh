#!/bin/sh
set -eu
image=$1
size=$(docker image inspect "$image" --format '{{.Size}}')
echo "Bytes $size"
test "$size" -le 400000000
docker run --rm "$image" sh -ec '
  test "$(id -u)" = 10001
  for t in uv mypy ruff pytest; do
    if command -v "$t"; then exit 1; fi
  done
  test -f migrations/env.py && test -f alembic.ini
  test ! -e .env && test ! -d .git && test ! -d tests
  alembic heads
'
file=$(mktemp)
trap 'rm -f "$file"' EXIT
docker save "$image" -o "$file"
docker run --rm -v "$file:/scan.tar:ro,Z" aquasec/trivy:0.53.0 image \
  --input /scan.tar --scanners vuln --severity HIGH,CRITICAL --exit-code 1 --no-progress
