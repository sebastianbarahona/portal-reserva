#!/usr/bin/env sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
podman build --format docker -f "$root/deploy/Containerfile.api" -t reservas-api:local "$root"
podman build --format docker -f "$root/deploy/Containerfile.portal" -t reservas-portal:local "$root"
