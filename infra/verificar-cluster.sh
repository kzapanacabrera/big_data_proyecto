#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
compose=(docker compose --env-file .env --env-file nodos/vm1.env -f compose.vm1.yml)
hdfs=("${compose[@]}" exec -T -e HADOOP_HOME=/opt/hadoop -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf namenode /opt/hadoop/bin/hdfs)
yarn=("${compose[@]}" exec -T -e HADOOP_HOME=/opt/hadoop -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf resourcemanager /opt/hadoop/bin/yarn)
kafka=("${compose[@]}" exec -T kafka)

case "${1:?Indica hadoop o kafka}" in
  hadoop)
    informe=$("${hdfs[@]}" dfsadmin -report)
    grep -F 'Live datanodes (3)' <<< "$informe"
    grep -E '^Name:|^Hostname:' <<< "$informe"
    nodos=$("${yarn[@]}" node -list -states RUNNING)
    grep -E 'Total Nodes:[[:space:]]*3$' <<< "$nodos"
    printf '%s\n' "$nodos"
    "${hdfs[@]}" dfs -mkdir -p /academico/verificacion
    printf '%s\n' 'HDFS responde en el clúster académico' |
      "${hdfs[@]}" dfs -put -f - /academico/verificacion/lectura.txt
    "${hdfs[@]}" dfs -cat /academico/verificacion/lectura.txt
    ;;
  kafka)
    bootstrap=10.77.36.11:9092,10.77.36.12:9092,10.77.36.13:9092
    "${kafka[@]}" /opt/kafka/bin/kafka-metadata-quorum.sh --bootstrap-server "$bootstrap" describe --status
    brokers=$("${kafka[@]}" /opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server "$bootstrap")
    for id in 1 2 3; do grep -E "\(id: $id([[:space:]]|\))" <<< "$brokers"; done
    "${kafka[@]}" /opt/kafka/bin/kafka-topics.sh --bootstrap-server "$bootstrap" --create --if-not-exists \
      --topic academico.eventos --partitions 3 --replication-factor 3 --config min.insync.replicas=2
    "${kafka[@]}" /opt/kafka/bin/kafka-topics.sh --bootstrap-server "$bootstrap" --describe --topic academico.eventos
    ;;
  *) exit 2 ;;
esac
