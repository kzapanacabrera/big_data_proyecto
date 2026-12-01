#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077

if [ ! -e .env ]; then
  temporary_env=$(mktemp .env.XXXXXX)
  trap 'rm -f -- "$temporary_env"' EXIT
  {
    printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 24)"
    printf 'MINIO_ROOT_USER=academico-admin\n'
    printf 'MINIO_ROOT_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  } > "$temporary_env"
  mv -- "$temporary_env" .env
fi
compose=(docker compose --env-file .env --env-file nodos/vm1.env -f compose.vm1.yml)
"${compose[@]}" config --quiet

if [ -z "$("${compose[@]}" ps --status running --quiet)" ]; then
  for port in 55432 9000 9001; do
    if [ -n "$(ss -H -ltn "sport = :$port")" ]; then
      printf 'Puerto ocupado en VM1: %s\n' "$port" >&2
      exit 2
    fi
  done
fi

"${compose[@]}" up -d --build --wait --wait-timeout 90 postgres minio
curl --fail --silent --show-error --max-time 5 --retry 12 --retry-all-errors --retry-delay 2 \
  http://127.0.0.1:9000/minio/health/ready

printf 'VM: %s\n' "$(hostname)"
"${compose[@]}" ps --format 'table {{.Service}}\t{{.Status}}\t{{.Ports}}'
printf 'PostgreSQL, prueba SQL SELECT 1: '
"${compose[@]}" exec -T postgres psql -U hive -d metastore_compat -Atqc 'SELECT 1'
printf 'MinIO, API local /minio/health/ready: HTTP 200\n'
