"""Publica las tablas Silver y los cinco conjuntos analíticos Gold."""

import argparse

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

CATALOGO = "academico"
ESQUEMA_EVENTOS = (
    "evento_id STRING, tipo STRING, fecha_evento TIMESTAMP, inscripcion_id STRING, "
    "estudiante_id STRING, materia_id STRING, periodo_id STRING, numero_sesion INT, "
    "estado_asistencia STRING, evaluacion STRING, calificacion INT"
)


def publicar(tabla, datos):
    (
        datos.writeTo(f"{CATALOGO}.{tabla}")
        .using("iceberg")
        .tableProperty("write.format.default", "parquet")
        .tableProperty("write.parquet.compression-codec", "snappy")
        .createOrReplace()
    )
    print(f"PUBLICADA {CATALOGO}.{tabla}", flush=True)


def procesar(spark, origen):
    for capa in ("silver", "gold"):
        spark.sql(f"CREATE NAMESPACE IF NOT EXISTS {CATALOGO}.{capa} LOCATION 's3a://{capa}/academico'")

    def csv(nombre, esquema, clave):
        datos = spark.read.schema(esquema).option("header", True).csv(f"{origen}/{nombre}.csv")
        return datos.dropna(subset=[clave]).dropDuplicates([clave])

    estudiantes = csv("estudiantes", "estudiante_id STRING, nombre STRING, apellidos STRING, sede STRING, carrera_id STRING, cohorte STRING", "estudiante_id")
    materias = csv("materias", "materia_id STRING, materia STRING, carrera_id STRING, nivel INT, creditos INT", "materia_id")
    periodos = csv("periodos", "periodo_id STRING, inicio DATE, fin DATE", "periodo_id")
    inscripciones = csv("inscripciones", "inscripcion_id STRING, estudiante_id STRING, materia_id STRING, periodo_id STRING, fecha_inscripcion DATE", "inscripcion_id")
    notas = csv("calificaciones", "inscripcion_id STRING, nota_final DOUBLE, aprobada INT", "inscripcion_id").filter(F.col("nota_final").between(0, 100))
    eventos = (
        spark.read.schema(ESQUEMA_EVENTOS).json(f"{origen}/eventos.jsonl")
        .dropna(subset=["evento_id", "fecha_evento", "inscripcion_id"])
        .filter(
            ((F.col("tipo") == "asistencia") & F.col("estado_asistencia").isin("presente", "tarde", "ausente"))
            | ((F.col("tipo") == "calificacion") & F.col("calificacion").between(0, 100))
        )
        .dropDuplicates(["evento_id"])
        .join(inscripciones.select("inscripcion_id", "estudiante_id", "materia_id", "periodo_id"),
              ["inscripcion_id", "estudiante_id", "materia_id", "periodo_id"])
    )
    asistencia = eventos.filter(F.col("tipo") == "asistencia").groupBy("inscripcion_id").agg(
        F.count("*").alias("sesiones"),
        F.sum(F.when(F.col("estado_asistencia") == "ausente", 1).otherwise(0)).alias("ausencias"),
        F.avg(F.when(F.col("estado_asistencia") == "presente", 1.0).when(F.col("estado_asistencia") == "tarde", 0.5).otherwise(0.0)).alias("tasa_asistencia"),
    )
    hechos = (
        inscripciones.join(estudiantes.select("estudiante_id", "sede", "carrera_id", "cohorte"), "estudiante_id")
        .join(materias.select("materia_id", "carrera_id", "materia", "creditos"), ["materia_id", "carrera_id"])
        .join(periodos, "periodo_id")
        .filter(F.col("fecha_inscripcion") < F.col("inicio"))
        .join(notas, "inscripcion_id", "left")
        .join(asistencia, "inscripcion_id", "left")
    ).cache()
    for nombre, datos in (
        ("estudiantes", estudiantes), ("materias", materias), ("periodos", periodos),
        ("eventos", eventos), ("inscripciones", hechos),
    ):
        publicar(f"silver.{nombre}", datos)

    matricula = hechos.groupBy("periodo_id", "sede", "carrera_id").agg(
        F.countDistinct("estudiante_id").alias("estudiantes"), F.count("*").alias("inscripciones"),
    )
    rendimiento = hechos.groupBy("periodo_id", "materia_id", "materia", "carrera_id").agg(
        F.count("nota_final").alias("evaluados"), F.avg("nota_final").alias("promedio"),
        F.avg("aprobada").alias("tasa_aprobacion"),
    )
    seguimiento = hechos.groupBy("periodo_id", "sede", "carrera_id", "estudiante_id", "cohorte").agg(
        F.avg("nota_final").alias("promedio"), F.avg("tasa_asistencia").alias("tasa_asistencia"),
        F.sum("ausencias").alias("ausencias"), F.sum("sesiones").alias("sesiones"),
    )
    por_sede = seguimiento.groupBy("periodo_id", "sede", "carrera_id").agg(
        F.sum("sesiones").alias("sesiones"), F.sum("ausencias").alias("ausencias"),
        F.avg("tasa_asistencia").alias("tasa_asistencia"),
    )
    oportunidad = periodos.select(
        "periodo_id", F.lead("periodo_id").over(Window.orderBy("inicio")).alias("periodo_siguiente"),
    ).dropna(subset=["periodo_siguiente"])
    activos = seguimiento.select(
        "estudiante_id", F.col("periodo_id").alias("periodo_siguiente"),
        F.lit(1).alias("continuo"),
    )
    retencion = (
        seguimiento.join(oportunidad, "periodo_id")
        .join(activos, ["estudiante_id", "periodo_siguiente"], "left")
        .fillna({"continuo": 0})
        .groupBy("periodo_id", "periodo_siguiente", "cohorte", "sede", "carrera_id")
        .agg(F.count("*").alias("estudiantes_base"), F.sum("continuo").alias("retenidos"), F.avg("continuo").alias("tasa_retencion"))
    )
    riesgo = seguimiento.withColumn(
        "riesgo",
        F.when(F.col("promedio").isNull() | F.col("tasa_asistencia").isNull(), "sin_datos")
        .when((F.col("promedio") < 51) | (F.col("tasa_asistencia") < 0.70), "alto")
        .when((F.col("promedio") < 60) | (F.col("tasa_asistencia") < 0.80), "medio")
        .otherwise("bajo"),
    )
    for nombre, datos in (
        ("matricula_periodo", matricula), ("rendimiento_materia", rendimiento),
        ("asistencia_periodo", por_sede), ("retencion_cohorte", retencion), ("riesgo_estudiantil", riesgo),
    ):
        publicar(f"gold.{nombre}", datos)
    hechos.unpersist()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origen", required=True)
    argumentos = parser.parse_args()
    sesion = SparkSession.builder.appName("Academico-Bronze-Silver-Gold").getOrCreate()
    try:
        procesar(sesion, argumentos.origen.rstrip("/"))
    finally:
        sesion.stop()
