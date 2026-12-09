#!/usr/bin/env sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
podman container exists reservas-api || { echo "El contenedor reservas-api no existe." >&2; exit 1; }
stamp=$(date -u +%Y%m%dT%H%M%SZ)
output_dir="$root/backups"
output="$output_dir/reservas-$stamp.sqlite3"
temporary="/data/reservas-backup-$stamp.sqlite3"
mkdir -p "$output_dir"
umask 077
cleanup() { podman exec reservas-api rm -f "$temporary" >/dev/null 2>&1 || true; }
trap cleanup EXIT
podman exec reservas-api python backup_database.py --output "$temporary"
podman cp "reservas-api:$temporary" "$output"
echo "Respaldo creado: $output"
