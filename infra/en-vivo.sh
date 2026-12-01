#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
compose=(docker compose --env-file infra/.env --env-file infra/nodos/vm1.env
  -f infra/compose.vm1.yml -f infra/compose.en-vivo.yml)
case "${1:-estado}" in
  iniciar)
    mkdir -p estado/streaming
    "${compose[@]}" config --quiet
    "${compose[@]}" up -d --build generador streaming
    ;;
  detener)
    "${compose[@]}" stop generador
    ;;
  estado)
    "${compose[@]}" ps generador streaming
    ;;
  tablero)
    (
      set -a
      . infra/.env
      set +a
      python3 academico/dashboard_en_vivo.py
    )
    ;;
  *)
    echo "Uso: bash infra/en-vivo.sh iniciar|detener|estado|tablero" >&2
    exit 2
    ;;
esac
