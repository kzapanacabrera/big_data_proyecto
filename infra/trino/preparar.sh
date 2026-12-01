#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

node=${1:?Indica vm1, vm2 o vm3}
source "nodos/$node.env"
umask 022
mkdir -p trino/config/catalog
chmod 0755 trino/config trino/config/catalog
cd trino/config

coordinator=false
heap=768m
if [ "$node" = vm1 ]; then
  coordinator=true
  heap=1024m
elif [ "$node" = vm3 ]; then
  heap=384m
fi
cat > config.properties <<CONFIG
coordinator=$coordinator
node-scheduler.include-coordinator=false
http-server.http.port=8080
discovery.uri=http://10.77.36.11:8080
CONFIG
if [ "$coordinator" = false ]; then
  sed -i '/^node-scheduler.include-coordinator=/d' config.properties
fi
cat > node.properties <<CONFIG
node.environment=academico
node.id=academico-$node
node.internal-address=$NODE_IP
node.data-dir=/data/trino
CONFIG
cat > jvm.config <<CONFIG
-server
-Xmx$heap
-XX:+UseG1GC
-XX:G1HeapRegionSize=8M
-XX:+ExplicitGCInvokesConcurrent
-XX:+ExitOnOutOfMemoryError
-XX:ReservedCodeCacheSize=128M
-Djdk.attach.allowAttachSelf=true
--sun-misc-unsafe-memory-access=allow
--enable-native-access=ALL-UNNAMED
CONFIG
cat > catalog/iceberg.properties <<'CONFIG'
connector.name=iceberg
hive.metastore.uri=thrift://10.77.36.11:9083
fs.s3.enabled=true
s3.endpoint=http://10.77.36.11:9000
s3.region=us-east-1
s3.path-style-access=true
s3.aws-access-key=${ENV:MINIO_ROOT_USER}
s3.aws-secret-key=${ENV:MINIO_ROOT_PASSWORD}
CONFIG
