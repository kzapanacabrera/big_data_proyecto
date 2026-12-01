#!/usr/bin/env bash
set -euo pipefail
umask 077
config=/tmp/academico-streaming.properties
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
exec /opt/spark/bin/spark-submit \
  --master 'local[2]' --driver-memory 1g \
  --properties-file "$config" \
  --repositories https://repo.maven.apache.org/maven2 \
  --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.9.2,org.apache.iceberg:iceberg-aws-bundle:1.9.2,org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.8 \
  /app/academico/spark_streaming.py \
  --servidores 10.77.36.11:9092,10.77.36.12:9092,10.77.36.13:9092 \
  --checkpoint file:///checkpoint --continuo
