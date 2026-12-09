#!/usr/bin/env sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
podman build -f "$root/deploy/Containerfile.test" -t reservas-api-test:local "$root"
podman run --rm reservas-api-test:local
