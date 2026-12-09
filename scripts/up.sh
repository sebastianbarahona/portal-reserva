#!/usr/bin/env sh
set -eu
port=${PORTAL_PORT:-8088}
podman network exists reservas-net || podman network create reservas-net >/dev/null
podman volume exists reservas-data || podman volume create reservas-data >/dev/null
podman rm -f reservas-api reservas-portal >/dev/null 2>&1 || true
podman run -d --name reservas-api --network reservas-net --network-alias api -e DATABASE_PATH=/data/reservas.sqlite3 -e TZ=America/Santiago -v reservas-data:/data reservas-api:local >/dev/null
attempt=0
until [ "$(podman inspect -f '{{.State.Health.Status}}' reservas-api 2>/dev/null || true)" = "healthy" ]; do
  attempt=$((attempt + 1))
  [ "$attempt" -lt 25 ] || { podman logs reservas-api >&2 || true; echo "La API no quedó saludable." >&2; exit 1; }
  sleep 1
done
podman run -d --name reservas-portal --network reservas-net -p "0.0.0.0:${port}:8080" reservas-portal:local >/dev/null
attempt=0
until [ "$(podman inspect -f '{{.State.Health.Status}}' reservas-portal 2>/dev/null || true)" = "healthy" ]; do
  attempt=$((attempt + 1))
  [ "$attempt" -lt 25 ] || { podman logs reservas-portal >&2 || true; echo "El portal no quedó saludable." >&2; exit 1; }
  sleep 1
done
echo "Portal disponible en http://127.0.0.1:${port}"
