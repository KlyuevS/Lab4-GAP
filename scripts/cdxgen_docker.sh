#!/usr/bin/env bash
set -euo pipefail

docker run --rm \
    -v /etc/os-release:/etc/os-release:ro \
    -v /var/lib/dpkg:/var/lib/dpkg:ro \
    -v "$PWD:/work" \
    -w /work \
    ghcr.io/cyclonedx/cdxgen:latest "$@"
