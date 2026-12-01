#!/usr/bin/env bash
set -euo pipefail

admin=()
if [ "$EUID" -ne 0 ]; then admin=(sudo); fi
if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  "${admin[@]}" apt-get update
  plan=$("${admin[@]}" apt-get --simulate --no-install-recommends install docker.io docker-compose-v2)
  if grep -q '^Remv ' <<< "$plan"; then
    printf '%s\n' "$plan"
    echo 'La instalación requiere revisar los paquetes existentes.' >&2
    exit 2
  fi
  "${admin[@]}" apt-get install -y --no-install-recommends docker.io docker-compose-v2
fi
"${admin[@]}" systemctl enable --now docker
"${admin[@]}" docker version --format '{{.Server.Version}}'
"${admin[@]}" docker compose version
