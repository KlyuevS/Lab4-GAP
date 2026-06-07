#!/usr/bin/env bash
set -euo pipefail

OSV_SCANNER_VERSION="${OSV_SCANNER_VERSION:-v2.3.8}"
ARCH="$(uname -m)"

sudo apt-get update
sudo apt-get install -y curl npm python3-pip

case "$ARCH" in
    x86_64) OSV_ARCH="amd64" ;;
    aarch64) OSV_ARCH="arm64" ;;
    *) echo "Unsupported arch: $ARCH" >&2; exit 1 ;;
esac

python3 -m pip install --user -r requirements.txt
sudo npm install -g @cyclonedx/cdxgen

curl -L --fail -o /tmp/osv-scanner \
    "https://github.com/google/osv-scanner/releases/download/${OSV_SCANNER_VERSION}/osv-scanner_linux_${OSV_ARCH}"
sudo install -m 0755 /tmp/osv-scanner /usr/local/bin/osv-scanner

cdxgen --version
osv-scanner --version
