#!/usr/bin/env sh
set -eu
podman container exists reservas-api || { echo "El contenedor reservas-api no existe. Ejecute ./scripts/up.sh primero." >&2; exit 1; }
exec podman exec -it reservas-api python create_admin.py
