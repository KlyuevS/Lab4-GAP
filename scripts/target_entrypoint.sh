#!/usr/bin/env bash
set -euo pipefail

mkdir -p "${RESULT_DIR:-/lab4/results}"

node_exporter --web.listen-address=:9100 &

python3 - <<'PY'
import os
import time

import psycopg

dsn = os.environ["DB_DSN"]
for _ in range(60):
    try:
        with psycopg.connect(dsn):
            raise SystemExit(0)
    except Exception:
        time.sleep(2)
raise SystemExit("Postgres is not available")
PY

while true; do
    python3 /lab4/scanner.py || true
    sleep "${SCAN_INTERVAL_SECONDS:-300}"
done
