#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077

if ! grep -q '^SUPERSET_SECRET_KEY=' .env; then
  printf 'SUPERSET_SECRET_KEY=%s\n' "$(openssl rand -hex 32)" >> .env
fi
if ! grep -q '^SUPERSET_PASSWORD=' .env; then
  printf 'SUPERSET_PASSWORD=%s\n' "$(openssl rand -hex 24)" >> .env
fi
docker compose --progress quiet --env-file .env --env-file nodos/vm1.env -f compose.vm1.yml up -d --build superset
curl --fail --silent --show-error --max-time 5 --retry 50 --retry-all-errors --retry-delay 4 \
  http://127.0.0.1:8090/health
printf '\nSuperset responde en el puerto local 8090 de VM1.\n'
