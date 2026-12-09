#!/usr/bin/env sh
set -eu
if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then
  echo "Uso: ./scripts/restore.sh <respaldo.sqlite3>" >&2
  exit 2
fi
if [ "$(podman inspect -f '{{.State.Running}}' reservas-api 2>/dev/null || true)" = "true" ]; then
  echo "Detenga la API antes de restaurar (./scripts/down.sh)." >&2
  exit 1
fi
printf 'Esto reemplazará la base persistente. Escriba RESTAURAR para continuar: '
read -r confirmation
[ "$confirmation" = "RESTAURAR" ] || { echo "Restauración cancelada."; exit 1; }
temporary_container="reservas-restore-tmp"
temporary_database="/data/reservas-restore-source.sqlite3"
podman rm -f "$temporary_container" >/dev/null 2>&1 || true
cleanup() { podman rm -f "$temporary_container" >/dev/null 2>&1 || true; }
trap cleanup EXIT
podman run -d --name "$temporary_container" -v reservas-data:/data reservas-api:local sleep infinity >/dev/null
podman cp "$1" "$temporary_container:$temporary_database"
podman exec "$temporary_container" python restore_database.py --input "$temporary_database"
echo "Restauración completada. Inicie el servicio con ./scripts/up.sh."
