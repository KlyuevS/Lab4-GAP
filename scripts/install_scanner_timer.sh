#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB_DSN_VALUE="${DB_DSN:-postgresql://lab4:lab4@localhost:5432/lab4}"
CDXGEN_CMD_VALUE="${CDXGEN_CMD:-${LAB_DIR}/scripts/cdxgen_docker.sh}"

sudo tee /etc/systemd/system/lab4-scanner.service >/dev/null <<EOF
[Unit]
Description=Lab4 CdxGen and OSV scan
After=network-online.target

[Service]
Type=oneshot
WorkingDirectory=${LAB_DIR}
Environment=DB_DSN=${DB_DSN_VALUE}
Environment=CDXGEN_CMD=${CDXGEN_CMD_VALUE}
ExecStart=/usr/bin/python3 ${LAB_DIR}/scanner.py
EOF

sudo tee /etc/systemd/system/lab4-scanner.timer >/dev/null <<'EOF'
[Unit]
Description=Run Lab4 scanner every 5 minutes

[Timer]
OnBootSec=1min
OnUnitActiveSec=5min
Unit=lab4-scanner.service

[Install]
WantedBy=timers.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now lab4-scanner.timer
sudo systemctl list-timers lab4-scanner.timer --no-pager
