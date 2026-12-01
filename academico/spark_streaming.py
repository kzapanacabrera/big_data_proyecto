"""Lee Kafka, conserva el mensaje crudo y calcula indicadores por hora."""

import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from spark_lotes import CATALOGO, ESQUEMA_EVENTOS


def procesar(spark, servidores, topic, checkpoint, continuo):
    for capa in ("bronze", "silver", "gold"):
        spark.sql(f"CREATE NAMESPACE IF NOT EXISTS {CATALOGO}.{capa} LOCATION 's3a://{capa}/academico'")
    spark.sql(f"""
        CREATE TABLE IF NOT EXISTS {CATALOGO}.bronze.eventos_kafka (
            topic STRING, partition_id INT, offset_id BIGINT, recibido_en TIMESTAMP, json STRING
        ) USING iceberg TBLPROPERTIES ('write.parquet.compression-codec'='snappy')
    """)
    spark.sql(f"""
        CREATE TABLE IF NOT EXISTS {CATALOGO}.silver.eventos_stream ({ESQUEMA_EVENTOS})
        USING iceberg TBLPROPERTIES ('write.parquet.compression-codec'='snappy')
    """)
    spark.sql(f"""
        CREATE TABLE IF NOT EXISTS {CATALOGO}.gold.indicadores_ventana (
            inicio TIMESTAMP, fin TIMESTAMP, tipo STRING, eventos BIGINT,
            promedio_nota DOUBLE, ausencias BIGINT
        ) USING iceberg TBLPROPERTIES ('write.parquet.compression-codec'='snappy')
    """)
    spark.sql(f"""
        CREATE TABLE IF NOT EXISTS {CATALOGO}.gold.actividad_minuto (
            inicio TIMESTAMP, fin TIMESTAMP, tipo STRING, sede STRING, carrera_id STRING,
            eventos BIGINT, ausencias BIGINT, notas_validas BIGINT, aprobadas BIGINT,
            suma_notas DOUBLE, ultima_actividad TIMESTAMP
        ) USING iceberg TBLPROPERTIES (
            'write.format.default'='parquet', 'write.parquet.compression-codec'='snappy'
        )
    """)

    def guardar(micro_lote, numero_lote):
        sql = micro_lote.sparkSession
        crudos = micro_lote.persist()
        crudos.createOrReplaceTempView("entrada_kafka")
        sql.sql(f"""
            MERGE INTO {CATALOGO}.bronze.eventos_kafka AS destino
            USING entrada_kafka AS origen
            ON destino.topic = origen.topic AND destino.partition_id = origen.partition_id
                AND destino.offset_id = origen.offset_id
            WHEN NOT MATCHED THEN INSERT *
        """)
        validos = crudos.select(F.from_json("json", ESQUEMA_EVENTOS).alias("evento")).select("evento.*")
        validos = validos.dropna(subset=["evento_id", "fecha_evento", "inscripcion_id"]).filter(
            ((F.col("tipo") == "asistencia") & F.col("estado_asistencia").isin("presente", "tarde", "ausente"))
            | ((F.col("tipo") == "calificacion") & F.col("calificacion").between(0, 100))
        ).dropDuplicates(["evento_id"])
        validos.createOrReplaceTempView("entrada_validada")
        sql.sql(f"""
            MERGE INTO {CATALOGO}.silver.eventos_stream AS destino
            USING entrada_validada AS origen
            ON destino.evento_id = origen.evento_id
            WHEN NOT MATCHED THEN INSERT *
        """)
        (
            sql.table(f"{CATALOGO}.silver.eventos_stream")
            .groupBy(F.window("fecha_evento", "1 hour").alias("ventana"), "tipo")
            .agg(F.count("*").alias("eventos"), F.avg("calificacion").alias("promedio_nota"),
                 F.sum(F.when(F.col("estado_asistencia") == "ausente", 1).otherwise(0)).alias("ausencias"))
            .selectExpr("ventana.start AS inicio", "ventana.end AS fin", "tipo", "eventos", "promedio_nota", "ausencias")
            .writeTo(f"{CATALOGO}.gold.indicadores_ventana")
            .overwrite(F.lit(True))
        )
        detalle = sql.table(f"{CATALOGO}.silver.eventos_stream").join(
            sql.table(f"{CATALOGO}.silver.estudiantes").select(
                "estudiante_id", "sede", "carrera_id",
            ),
            "estudiante_id", "left",
        ).fillna({"sede": "Sin sede", "carrera_id": "Sin carrera"})
        (
            detalle.groupBy(
                F.window("fecha_evento", "1 minute").alias("ventana"),
                "tipo", "sede", "carrera_id",
            )
            .agg(
                F.count("*").alias("eventos"),
                F.sum(F.when(F.col("estado_asistencia") == "ausente", 1).otherwise(0))
                .alias("ausencias"),
                F.count("calificacion").alias("notas_validas"),
                F.sum(F.when(F.col("calificacion") >= 51, 1).otherwise(0)).alias("aprobadas"),
                F.sum(F.coalesce(F.col("calificacion"), F.lit(0))).cast("double")
                .alias("suma_notas"),
                F.max("fecha_evento").alias("ultima_actividad"),
            )
            .selectExpr(
                "ventana.start AS inicio", "ventana.end AS fin", "tipo", "sede",
                "carrera_id", "eventos", "ausencias", "notas_validas", "aprobadas",
                "suma_notas", "ultima_actividad",
            )
            .writeTo(f"{CATALOGO}.gold.actividad_minuto")
            .overwrite(F.lit(True))
        )
        print(f"MICROLOTE {numero_lote}: {crudos.count()} mensajes Kafka", flush=True)
        crudos.unpersist()

    entrada = (
        spark.readStream.format("kafka").option("kafka.bootstrap.servers", servidores)
        .option("subscribe", topic).option("startingOffsets", "earliest")
        .load().selectExpr("topic", "partition AS partition_id", "offset AS offset_id",
                           "timestamp AS recibido_en", "CAST(value AS STRING) AS json")
    )
    escritor = entrada.writeStream.option("checkpointLocation", checkpoint).foreachBatch(guardar)
    disparador = escritor.trigger(processingTime="30 seconds") if continuo else escritor.trigger(availableNow=True)
    consulta = disparador.start()
    print(f"STREAMING_ACTIVO {consulta.id} topic={topic}", flush=True)
    consulta.awaitTermination()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servidores", required=True)
    parser.add_argument("--topic", default="academico.eventos")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--continuo", action="store_true")
    argumentos = parser.parse_args()
    sesion = SparkSession.builder.appName("Academico-Structured-Streaming").getOrCreate()
    try:
        procesar(sesion, argumentos.servidores, argumentos.topic, argumentos.checkpoint, argumentos.continuo)
    finally:
        sesion.stop()
