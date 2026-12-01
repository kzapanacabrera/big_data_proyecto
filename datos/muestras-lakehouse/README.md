# Muestras reales de Parquet y metadatos Iceberg

Estos archivos se copiaron desde MinIO el 30 de noviembre de 2026, hora de Bolivia, durante la revisión de la entrega.

| Archivo | Contenido |
| --- | --- |
| [silver.estudiantes.parquet](silver.estudiantes.parquet) | Archivo Parquet activo de los 720 estudiantes de Silver. |
| [silver.estudiantes.metadata.json](silver.estudiantes.metadata.json) | Metadatos vigentes de la tabla Iceberg de estudiantes al tomar la copia. |
| [gold.matricula_periodo.parquet](gold.matricula_periodo.parquet) | Archivo Parquet activo de las 60 filas de matrícula por periodo, sede y carrera. |
| [gold.matricula_periodo.metadata.json](gold.matricula_periodo.metadata.json) | Metadatos vigentes de la tabla Iceberg de matrícula al tomar la copia. |
| [procedencia.json](procedencia.json) | Dirección original de cada objeto en S3, tamaño y SHA-256 de la copia. |

Las tablas completas funcionan sobre MinIO en VM1, con el catálogo Hive y acceso desde Spark y Trino. Sus archivos de datos, manifiestos y snapshots se encuentran bajo `s3a://silver/academico/estudiantes/` y `s3a://gold/academico/matricula_periodo/`. El JSON de metadatos referencia otros objetos del almacén.

Para consultar el inventario de las trece tablas, sus esquemas, conteos, rutas y formatos, abre [el registro del catálogo](../../evidencias/35-entrega-catalogo.json). Para ejecutar consultas usa el [cliente Trino](../../academico/trino_consultar.py).

Desde la terminal de VM1, entra al proyecto y consulta una muestra del inventario.

```bash
cd ~/bigdata-academico
python3 academico/trino_consultar.py --sql 'SELECT file_format, file_path, record_count FROM iceberg.gold."matricula_periodo$files"'
```
