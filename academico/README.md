# Datos y análisis del sistema académico

El [flujo continuo](../GUIA_STREAMING_CONTINUO.md) genera eventos actuales con Faker, los publica en Kafka y actualiza el tablero de actividad en vivo de Superset. El código está en [generar_continuo.py](generar_continuo.py) y [dashboard_en_vivo.py](dashboard_en_vivo.py). Spark publica la agregación por minuto en `iceberg.gold.actividad_minuto`, además de sus indicadores horarios.

Faker genera los nombres y apellidos ficticios con la configuración regional `es_MX`. La simulación sitúa la universidad ficticia en cinco sedes bolivianas y reparte los estudiantes entre Sistemas, Administración e Ingeniería Industrial. La semilla `20261128` y la versión de Faker fijada en `requirements.txt` permiten reproducir el conjunto.

## Archivos Bronze

| Archivo | Unidad y clave |
| --- | --- |
| `estudiantes.csv` | Una fila por estudiante, con identificador, nombre sintético, sede, carrera y cohorte. |
| `materias.csv` | Una fila por materia y carrera, con nivel y créditos. |
| `periodos.csv` | Una fila por semestre, con sus fechas de inicio y cierre. |
| `inscripciones.csv` | Una fila por estudiante, materia y periodo. `inscripcion_id` relaciona las calificaciones y los eventos. |
| `calificaciones.csv` | Una nota final por inscripción, ponderada con dos parciales y un final. |
| `eventos.jsonl` | Un evento por línea, con identificador único y marca de tiempo UTC. |
| `manifiesto.json` | Semilla, procedencia y conteos de la generación. |

Cada inscripción tiene 24 sesiones y tres evaluaciones. La nota final pondera 30 %, 30 % y 40 % y usa 51 sobre 100 como umbral de aprobación de la simulación. La asistencia y las notas correlacionan con el perfil de cada estudiante. El modelo aplica distintas probabilidades de continuación para que la retención pueda medirse entre periodos.

## Reglas de procesamiento

| Trayecto | Transformación y resultado verificado |
| --- | --- |
| Archivos → Bronze | Los CSV, el JSONL y el manifiesto se conservan en MinIO. Se comparó el SHA-256 de los siete objetos con el original. Para el ETL distribuido se cargan los seis archivos de datos en HDFS. |
| Bronze de archivos → Silver | Spark aplica esquemas, descarta claves nulas, deduplica por identificador y valida los rangos de calificación y estados de asistencia. El JOIN comprueba la correspondencia de los eventos con las inscripciones. Las notas y la asistencia se incorporan mediante uniones izquierdas para conservar las inscripciones. Trino leyó 720 estudiantes, 7.384 inscripciones y 199.368 eventos. |
| Kafka → Bronze y Silver | Bronze conserva cada mensaje junto con su partición y su offset. Silver valida el JSON y deduplica por identificador de evento. En la primera prueba, 341.487 mensajes de Kafka produjeron 199.368 eventos únicos. El conteo de Kafka incluye los mensajes repetidos del reintento de publicación. |
| Silver → Gold | Spark agrega los hechos académicos en cinco tablas de análisis y resume los eventos en ventanas UTC de una hora por tipo. Las salidas analíticas se consultan en Trino mediante Iceberg y archivos Parquet con compresión Snappy. |

[Evidencias de las capas y resultados](../evidencias/README.md)

```shell
python -m pip install -r academico/requirements.txt
python academico/generar.py --destino datos/nueva-generacion
python academico/verificar.py datos/nueva-generacion
```

## Datasets analíticos

- **Matrícula por periodo**. Estudiantes e inscripciones por sede y carrera.
- **Rendimiento por materia**. Promedios y tasa de aprobación por materia y periodo.
- **Asistencia por periodo**. Sesiones, ausencias y asistencia ponderada por sede y carrera.
- **Retención por cohorte**. Proporción de estudiantes que vuelven a inscribirse en el periodo siguiente. Se excluye el último semestre de la base porque aún no tiene un periodo posterior observado.
- **Riesgo estudiantil**. Clasificación por asistencia y promedio de cada estudiante y semestre. Los umbrales se usan para la demostración con datos sintéticos.
- **Indicadores por ventana**. Conteo de eventos, ausencias y promedio de notas por hora de evento y tipo.

La [guía de despliegue](../infra/README.md) indica cómo publicar los eventos en Kafka, procesarlos con Spark y revisar los resultados con Trino y Superset.

## Tableros para la toma de decisiones

Cada tablero muestra dos KPI del historial disponible, una evolución por periodo y dos comparaciones. Las tasas se calculan con sus respectivos denominadores para que los grupos pequeños tengan el peso que corresponde.

| Tablero y tabla Gold | KPI | Gráficos y decisión |
| --- | --- | --- |
| Matrícula · `matricula_periodo` | Inscripciones y sedes con matrícula | Evolución, sede y carrera para distribuir cupos y carga docente. |
| Rendimiento · `rendimiento_materia` | Nota media sobre 100 y tasa de aprobación | Evolución, aprobación por carrera y ocho materias con menor aprobación para priorizar apoyo académico. |
| Asistencia · `asistencia_periodo` | Ausencias y tasa de ausentismo | Evolución, sede y carrera para orientar el seguimiento de asistencia. |
| Retención · `retencion_cohorte` | Continuaciones observadas y tasa de retención | Evolución, cohorte y sede para orientar campañas de reinscripción. La cohorte de ingreso y el periodo de medición se distinguen en los gráficos. |

Las inscripciones y las continuaciones son conteos de registros del historial. Una persona puede aportar en más de un periodo. El tablero de retención sólo incluye periodos con un semestre siguiente observado.
