#!/usr/bin/env bash
set -euo pipefail

INTERVAL_SECONDS="${INTERVAL_SECONDS:-300}"
export DB_DSN="${DB_DSN:-postgresql://lab4:lab4@localhost:5432/lab4}"

while true; do
    date -Is
    python3 scanner.py || true
    sleep "$INTERVAL_SECONDS"
done
