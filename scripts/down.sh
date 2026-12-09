#!/usr/bin/env sh
set -eu
podman rm -f reservas-portal reservas-api >/dev/null 2>&1 || true
