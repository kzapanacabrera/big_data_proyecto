#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source .env

origen=${1:?Indica la ruta de la carpeta Bronze}
endpoint=http://127.0.0.1:9000
solicitud() {
  printf 'user = "%s:%s"\n' "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" |
    curl --config - --aws-sigv4 'aws:amz:us-east-1:s3' --silent --show-error "$@"
}

for capa in bronze silver gold; do
  estado=$(solicitud --head --output /dev/null --write-out '%{http_code}' "$endpoint/$capa")
  case "$estado" in
    200) ;;
    404) solicitud --fail --request PUT --output /dev/null "$endpoint/$capa" ;;
    *) printf 'Error al consultar el bucket %s: HTTP %s\n' "$capa" "$estado" >&2; exit 2 ;;
  esac
  printf 'Bucket %s disponible\n' "$capa"
done

for archivo in estudiantes.csv materias.csv periodos.csv inscripciones.csv calificaciones.csv eventos.jsonl manifiesto.json; do
  url="$endpoint/bronze/academico/$archivo"
  original=$(sha256sum "$origen/$archivo")
  existente=$(solicitud --head --output /dev/null --write-out '%{http_code}' "$url")
  case "$existente" in
    200) ;;
    404) solicitud --fail --upload-file "$origen/$archivo" --output /dev/null "$url" ;;
    *) printf 'Error al consultar %s: HTTP %s\n' "$archivo" "$existente" >&2; exit 3 ;;
  esac
  remoto=$(solicitud --fail "$url" | sha256sum)
  if [ "${original%% *}" != "${remoto%% *}" ]; then
    printf 'El contenido remoto no coincide: %s\n' "$archivo" >&2
    exit 4
  fi
  printf 's3://bronze/academico/%s | SHA-256 %s\n' "$archivo" "${original%% *}"
done
