#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
modo=${1:?Indica yarn, lotes, lotes-yarn o streaming}
shift
spark=apache/spark:3.5.8
rutas=(--volume "$PWD/../academico:/app/academico:ro" --volume "$PWD/../datos/bronze:/datos/bronze:ro")
comun=(docker run --rm --network host --user 0:0 --env SPARK_LOCAL_IP=10.77.36.11)

if [ "$modo" = yarn ]; then
  compose=(docker compose --env-file .env --env-file nodos/vm1.env -f compose.vm1.yml)
  mkdir -p hadoop/cliente
  "${compose[@]}" cp namenode:/tmp/academico-hadoop-conf/. hadoop/cliente/
  "${comun[@]}" --name bigdata-academico-spark-yarn \
    --add-host vm2:10.77.36.12 --add-host vm3:10.77.36.13 --add-host ubuntuserver:10.77.36.11 \
    --volume "$PWD/hadoop/cliente:/etc/hadoop/conf:ro" --env HADOOP_CONF_DIR=/etc/hadoop/conf \
    --entrypoint /opt/spark/bin/spark-submit "$spark" \
    --master yarn --deploy-mode client --class org.apache.spark.examples.SparkPi \
    --num-executors 1 --executor-cores 1 --executor-memory 512m \
    --conf spark.executor.memoryOverhead=256m \
    --conf spark.yarn.am.memory=512m --conf spark.yarn.am.memoryOverhead=256m \
    --conf spark.yarn.submit.file.replication=1 \
    --conf spark.hadoop.dfs.replication=1 \
    --conf spark.driver.host=10.77.36.11 --conf spark.driver.bindAddress=10.77.36.11 \
    /opt/spark/examples/jars/spark-examples_2.12-3.5.8.jar 8
  exit
fi

source .env
umask 077
config=$(mktemp)
trap 'rm -f -- "$config"' EXIT
cat > "$config" <<CONF
spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions
spark.sql.catalog.academico=org.apache.iceberg.spark.SparkCatalog
spark.sql.catalog.academico.type=hive
spark.sql.catalog.academico.uri=thrift://10.77.36.11:9083
spark.sql.catalog.academico.io-impl=org.apache.iceberg.aws.s3.S3FileIO
spark.sql.catalog.academico.s3.endpoint=http://10.77.36.11:9000
spark.sql.catalog.academico.s3.path-style-access=true
spark.sql.catalog.academico.s3.access-key-id=$MINIO_ROOT_USER
spark.sql.catalog.academico.s3.secret-access-key=$MINIO_ROOT_PASSWORD
spark.sql.session.timeZone=UTC
spark.sql.shuffle.partitions=6
spark.jars.ivy=/ivy
CONF
paquetes=org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.9.2,org.apache.iceberg:iceberg-aws-bundle:1.9.2
spark_opts=(--master 'local[2]' --driver-memory 1g)
case "$modo" in
  lotes)
    app=(spark_lotes.py --origen file:///datos/bronze)
    ;;
  lotes-yarn)
    compose=(docker compose --env-file .env --env-file nodos/vm1.env -f compose.vm1.yml)
    mkdir -p hadoop/cliente
    "${compose[@]}" cp namenode:/tmp/academico-hadoop-conf/. hadoop/cliente/
    hdfs=("${compose[@]}" exec -T -e HADOOP_HOME=/opt/hadoop -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf namenode /opt/hadoop/bin/hdfs)
    raiz=/academico/defensa
    origen="$raiz/bronze"
    java_release=11.0.33.1
    java_archive="OpenJDK11U-jre_x64_linux_hotspot_${java_release}_1.tar.gz"
    java_hdfs="$raiz/$java_archive"
    java_home="./java11/jdk-$java_release+1-jre"
    "${hdfs[@]}" dfs -mkdir -p "$origen" "$raiz/eventos-spark"
    if ! "${hdfs[@]}" dfs -test -e "$java_hdfs"; then
      descarga=$(mktemp)
      trap 'rm -f -- "$config" "$descarga"' EXIT
      curl -fsSL --retry 2 --max-time 180 \
        "https://github.com/adoptium/temurin11-binaries/releases/download/jdk-$java_release%2B1/$java_archive" \
        -o "$descarga"
      printf '%s  %s\n' 'e32167b352a56497b0ac401409321c00948e0a4131d9d1f92abf0f901e7bf62d' "$descarga" | sha256sum -c
      "${hdfs[@]}" dfs -Ddfs.replication=1 -put - "$java_hdfs" < "$descarga"
      rm -f -- "$descarga"
    fi
    for nombre in estudiantes.csv materias.csv periodos.csv inscripciones.csv calificaciones.csv eventos.jsonl; do
      if ! "${hdfs[@]}" dfs -test -e "$origen/$nombre"; then
        "${hdfs[@]}" dfs -Ddfs.replication=1 -put - "$origen/$nombre" < "../datos/bronze/$nombre"
      fi
    done
    comun+=(--name bigdata-academico-etl-yarn
      --add-host vm2:10.77.36.12 --add-host vm3:10.77.36.13 --add-host ubuntuserver:10.77.36.11
      --volume "$PWD/hadoop/cliente:/etc/hadoop/conf:ro" --env HADOOP_CONF_DIR=/etc/hadoop/conf)
    spark_opts=(--master yarn --deploy-mode client --driver-memory 1g
      --num-executors 3 --executor-cores 1 --executor-memory 640m
      --conf spark.executor.memoryOverhead=384m
      --conf spark.yarn.am.memory=1152m --conf spark.yarn.am.memoryOverhead=384m
      --archives "hdfs://10.77.36.11:8020$java_hdfs#java11"
      --conf "spark.yarn.appMasterEnv.JAVA_HOME=$java_home"
      --conf "spark.executorEnv.JAVA_HOME=$java_home"
      --conf spark.yarn.submit.file.replication=1 --conf spark.hadoop.dfs.replication=1
      --conf spark.scheduler.minRegisteredResourcesRatio=1.0
      --conf spark.scheduler.maxRegisteredResourcesWaitingTime=900s
      --conf spark.driver.host=10.77.36.11 --conf spark.driver.bindAddress=10.77.36.11
      --conf spark.executorEnv.AWS_REGION=us-east-1
      --conf spark.eventLog.enabled=true
      --conf "spark.eventLog.dir=hdfs://10.77.36.11:8020$raiz/eventos-spark")
    if [ -n "${SPARK_YARN_JARS_LOCAL:-}" ]; then
      spark_opts+=(--conf "spark.yarn.jars=local:${SPARK_YARN_JARS_LOCAL%/}/*")
    fi
    app=(spark_lotes.py --origen "hdfs://10.77.36.11:8020$origen")
    ;;
  streaming)
    comun+=(--name bigdata-academico-streaming)
    mkdir -p ../estado/streaming
    rutas+=(--volume "$PWD/../estado/streaming:/checkpoint")
    paquetes+=,org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.8
    app=(spark_streaming.py --servidores 10.77.36.11:9092,10.77.36.12:9092,10.77.36.13:9092 --checkpoint file:///checkpoint "$@")
    ;;
  *)
    echo "Modo desconocido: $modo" >&2
    exit 2
    ;;
esac
"${comun[@]}" "${rutas[@]}" --volume "$config:/run/spark.properties:ro" --volume bigdata-academico_ivy:/ivy \
  --env AWS_REGION=us-east-1 --entrypoint /opt/spark/bin/spark-submit "$spark" \
  "${spark_opts[@]}" --properties-file /run/spark.properties \
  --repositories https://repo.maven.apache.org/maven2 --packages "$paquetes" "/app/academico/${app[0]}" "${app[@]:1}"
