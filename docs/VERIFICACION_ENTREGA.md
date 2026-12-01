# Verificación de la entrega del sistema académico

**Fecha de revisión** · 30 de noviembre de 2026, hora de Bolivia. Los registros de Ubuntu marcan 1 de diciembre en UTC, que corresponde a la noche del 30 en Bolivia. La revisión comenzó aproximadamente a las 21:22.

El [índice principal](../README.md) localiza los trece entregables de la consigna. Este informe registra las pruebas de la sesión actual y los recursos observados. El Word conserva las pruebas de su fecha de preparación y el ETL distribuido anterior.

La [comprobación de cierre](../evidencias/35-entrega-final.txt), tomada a las 21:36 de Bolivia, confirmó los 18 servicios Compose de las tres VM y el lector continuo de Spark en ejecución.

## Servicios y nodos

| Comprobación | Resultado de la revisión | Registro |
| --- | --- | --- |
| SSH y carpetas | Las tres VM respondieron. Cada cuenta tiene su carpeta `~/bigdata-academico`. | [VM1](../evidencias/35-entrega-vm1.txt), [VM2](../evidencias/35-entrega-vm2.txt) y [VM3](../evidencias/35-entrega-vm3.txt) |
| Docker Compose | 10 servicios en VM1 y 4 en cada worker, todos en ejecución. Los tres Compose se validaron con `config --quiet`. | Registros por VM |
| Red privada | `bigdata-interfaces` y `bigdata-tunel` activos en las tres VM. IP `10.77.36.11`, `.12` y `.13`. | Registros por VM |
| HDFS | Tres DataNodes vivos. Archivo de prueba de 40 bytes en estado HEALTHY y tres copias en las tres VM. Seis fuentes del ETL disponibles en HDFS. | [Prueba del clúster](../evidencias/35-entrega-cluster.txt) |
| YARN | Tres NodeManagers RUNNING. El historial estaba vacío al inicio de la sesión posterior a los reinicios. La prueba de cómputo de esta revisión se documenta al final de esta página. | [Clúster](../evidencias/35-entrega-cluster.txt) y [prueba YARN](../evidencias/35-entrega-yarn.txt) |
| Kafka | Quorum con tres votantes. Tres particiones de `academico.eventos`, réplica 3 e ISR `1,2,3` en cada partición. El quorum informó retraso máximo cero al consultarlo. | [Prueba del clúster](../evidencias/35-entrega-cluster.txt) |
| Trino y catálogo | Coordinador y dos workers activos. PostgreSQL registró 13 tablas de usuario en Hive. Se leyeron las tablas por Trino. | [Clúster](../evidencias/35-entrega-cluster.txt) e [inventario](../evidencias/35-entrega-catalogo.json) |
| Interfaces individuales | DataNode, NodeManager y `Trino /v1/info` respondieron HTTP 200 en cada VM. | Registros por VM |
| MinIO y originales | API disponible. Los siete objetos Bronze coinciden por SHA-256 con las fuentes. El validador confirmó integridad de los datos y más de 100.000 eventos. | [Prueba del clúster](../evidencias/35-entrega-cluster.txt) |

## Datos y capas Medallion

La revisión final del catálogo se tomó aproximadamente a las 21:27 de Bolivia, después de la recuperación del streaming. Las trece tablas tienen formato Parquet y el DDL declara compresión Snappy. Los archivos y sus ubicaciones completas están en [el inventario JSON](../evidencias/35-entrega-catalogo.json).

| Capa | Tabla | Filas |
| --- | --- | ---: |
| Bronze | `eventos_kafka` | 341.547 |
| Silver | `estudiantes` | 720 |
| Silver | `materias` | 48 |
| Silver | `periodos` | 4 |
| Silver | `inscripciones` | 7.384 |
| Silver | `eventos` | 199.368 |
| Silver | `eventos_stream` | 199.408 |
| Gold | `matricula_periodo` | 60 |
| Gold | `rendimiento_materia` | 120 |
| Gold | `asistencia_periodo` | 60 |
| Gold | `retencion_cohorte` | 89 |
| Gold | `riesgo_estudiantil` | 1.846 |
| Gold | `indicadores_ventana` | 116 |

Se recuperaron dos archivos reales de datos y sus metadatos Iceberg. Están en [datos/muestras-lakehouse](../datos/muestras-lakehouse), junto con la dirección de origen y SHA-256 de cada copia. Las tablas completas permanecen en MinIO de VM1, en los buckets Bronze, Silver y Gold. Los metadatos Iceberg locales referencian objetos del almacenamiento remoto.

## Streaming y SQL

Al comenzar la revisión, el proceso continuo estaba detenido y el checkpoint conservaba los commits 0, 1 y 2. Se arrancó el lector existente con `bash infra/ejecutar-spark-vm1.sh streaming --continuo`. El microlote 3 procesó 40 mensajes pendientes y los totales terminaron en 341.547 mensajes Bronze, 199.408 eventos únicos Silver y 116 filas de ventana Gold.

El lote de recuperación tardó alrededor de 41 segundos y superó el intervalo de disparo de 30 segundos configurado. El registro notificó el retraso del intervalo y el microlote terminó con las tablas actualizadas. [Prueba del lector y sus resultados](../evidencias/35-entrega-streaming.txt)

Las diez consultas documentadas se ejecutaron desde VM2 contra el coordinador de Trino y devolvieron resultados. Su registro comenzó a las 21:23 de Bolivia, antes de completarse el microlote de recuperación. Por eso la consulta de indicadores diarios refleja el estado de esa medición. [SQL original](../academico/consultas.sql) y [resultados de las diez consultas](../evidencias/35-entrega-sql.txt)

## Dashboards y exportación

Los cuatro dashboards estaban publicados y sus veinte elementos devolvieron datos con actualización forzada por la API. Cada tablero tiene dos tarjetas KPI y tres gráficos de análisis.

| Dashboard | KPI verificados |
| --- | --- |
| Matrícula | 7.384 inscripciones y 5 sedes |
| Rendimiento | Nota media aproximada de 70,8 y aprobación del 93,1 % |
| Asistencia | 24.776 ausencias y ausentismo del 14,0 % |
| Retención | 1.126 continuaciones y retención del 86,3 % |

La verificación de esta sesión utilizó la API de Superset. Las [capturas de los tableros finales](../evidencias/capturas) y la [prueba de navegador del 29 de noviembre](../evidencias/31-superset-tableros.txt) documentan su presentación visual.

Se guardó una [exportación nativa de Superset](../academico/superset/dashboards-academicos.zip) con cuatro dashboards, veinte gráficos, cuatro datasets, la conexión a Trino y metadatos de exportación. [Resultado de cada gráfico y KPI](../evidencias/35-entrega-dashboards.json)

## Recursos observados en las VM

Estas son muestras al comienzo de la verificación, antes de lanzar la prueba nueva de YARN. CPU y memoria de contenedores corresponden al instante de `docker stats --no-stream`.

| VM | CPU lógicas | RAM total | RAM disponible | Swap usada | Disco libre |
| --- | ---: | ---: | ---: | ---: | --- |
| VM1 | 4 | 13.209 MiB | 8.948 MiB | 0 MiB | 4,9 GiB |
| VM2 | 3 | 2.968 MiB | 916 MiB | 0 MiB | 22 GiB |
| VM3 | 4 | 3.398 MiB | 1.186 MiB | 27 MiB | 7,7 GiB |

VM1 dedicaba aproximadamente 1,172 GiB al coordinador Trino y 872,3 MiB a Hive. VM2 usaba 751,2 MiB en su worker Trino. En VM3 se observaron 546,3 MiB en Trino y 384,1 MiB en Kafka. Las cifras completas de CPU y memoria por contenedor están en [VM1](../evidencias/35-entrega-vm1.txt), [VM2](../evidencias/35-entrega-vm2.txt) y [VM3](../evidencias/35-entrega-vm3.txt).

El ETL académico de la defensa leyó 61.109.684 bytes de HDFS y terminó en 7 min 14 s. Sus registros identifican 81 tareas exitosas en VM1 y 11 en VM2. Esa prueba corresponde a `application_1795911478566_0001`. [Evidencia del ETL distribuido](../evidencias/25-etl-academico-yarn.txt)

## Prueba nueva de Spark sobre YARN

La aplicación `application_1796074249483_0001` terminó FINISHED con resultado SUCCEEDED y una aproximación de π de `3.139158923948655`. Su ApplicationMaster se ejecutó en VM2. YARN registró 401.780 ms, aproximadamente 6 min 42 s, incluida la preparación del contenedor y la transferencia inicial de las bibliotecas a través de HDFS. [Estado final y resultado](../evidencias/35-entrega-yarn.txt)

La prueba crea una entrada actual en el ResourceManager después de los reinicios. Para demostrar la transformación académica distribuida, se conserva además el registro anterior del ETL `application_1795911478566_0001`, con sus cinco tablas Silver y cinco Gold.

## Correspondencia entre fuentes locales y desplegadas

Las copias de los tres archivos Compose y de las variables de cada nodo coinciden por SHA-256 con las que están en Ubuntu. La comparación completa cubrió 27 archivos públicos en VM1, 9 en VM2 y 7 en VM3. Se encontraron diferencias pequeñas en tres archivos.

- En VM1, `academico/spark_lotes.py` imprime las tablas publicadas sin `flush=True`. La copia local fuerza la salida inmediata del mensaje. La lógica del ETL coincide.
- En VM3, la versión desplegada de `servicios-comunes.yml` carece de los nombres adicionales `extra_hosts` y de las variables opcionales de umbral de disco incorporadas después a la fuente compartida.
- En VM3, `hadoop/iniciar.sh` utiliza los umbrales de disco predeterminados. Las direcciones privadas están configuradas y el NodeManager respondió RUNNING durante la revisión.

Las dos configuraciones observadas de VM3 se conservaron como [copias documentales](configuracion-observada/vm3/infra). La estructura de desarrollo utiliza la configuración común actual de [infra](../infra). Las pruebas del clúster registran el comportamiento del despliegue observado.

[Comparación VM1](../evidencias/35-entrega-integridad-vm1.json) · [Comparación VM2](../evidencias/35-entrega-integridad-vm2.json) · [Comparación VM3](../evidencias/35-entrega-integridad-vm3.json)
