#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

node=${1:?Indica vm1, vm2 o vm3}
phase=${2:?Indica validar, descargar, coordinacion, trabajadores o kafka}
case "$node" in
  vm1|vm2|vm3) ;;
  *) exit 2 ;;
esac

compose=(docker compose --env-file "nodos/$node.env")
if [ "$node" = vm1 ]; then compose+=(--env-file .env); fi
compose+=(-f "compose.$node.yml")

case "$phase" in
  validar)
    "${compose[@]}" config --quiet
    source "nodos/$node.env"
    ip -4 address show dev lo | grep -F " $NODE_IP/32"
    ports=(8040 8041 8042 8080 9092 9093 9864 9866 9867)
    if [ "$node" = vm1 ]; then ports+=(8020 8030 8031 8032 8033 8088 8090 9083 9870); fi
    for port in "${ports[@]}"; do
      if [ -n "$(ss -H -ltn "sport = :$port")" ]; then
        printf 'Puerto en uso en %s: %s\n' "$node" "$port" >&2
        exit 3
      fi
    done
    printf '%s | Compose válido, IP privada presente y puertos disponibles\n' "$node"
    ;;
  descargar)
    "${compose[@]}" pull datanode kafka
    ;;
  coordinacion)
    test "$node" = vm1
    "${compose[@]}" up -d namenode resourcemanager
    ;;
  trabajadores)
    "${compose[@]}" up -d datanode nodemanager
    ;;
  kafka)
    "${compose[@]}" up -d kafka
    ;;
  *)
    echo "Fase desconocida: $phase" >&2
    exit 2
    ;;
esac
