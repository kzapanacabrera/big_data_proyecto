#!/usr/bin/env bash
set -euo pipefail
umask 077

proyecto="$HOME/bigdata-academico"
mkdir -p "$proyecto/auditoria"
registro="$proyecto/auditoria/preparacion-$(date -u +%Y%m%dT%H%M%SZ).log"
{
  printf 'Host: %s | Carpeta: %s\n' "$(hostname)" "$proyecto"
  if command -v docker >/dev/null; then
    docker_cmd=(docker)
    if ! docker ps --quiet >/dev/null 2>&1; then docker_cmd=(sudo docker); fi
    printf 'Contenedores Docker antes de la preparación:\n'
    "${docker_cmd[@]}" ps --format 'table {{.ID}}\t{{.Names}}\t{{.Ports}}'
    activos=$("${docker_cmd[@]}" ps --quiet)
    if [ -n "$activos" ]; then
      mapfile -t ids <<< "$activos"
      "${docker_cmd[@]}" stop "${ids[@]}"
    fi
    test -z "$("${docker_cmd[@]}" ps --quiet)"
    printf 'Contenedores Docker activos tras la preparación: 0\n'
  else
    printf 'Docker requiere instalación.\n'
  fi
  printf '\nPuertos TCP y UDP después de la preparación:\n'
  ss -H -lntu
  printf '\nRecursos de la VM:\n'
  free -m
  df -h "$proyecto"
} | tee "$registro"
