# Memoria del proyecto Big Data

Para retomar el proyecto en otra sesión, abre la [guía de contexto para otra IA](CONTEXTO_PARA_OTRA_IA.md). Reúne el último estado documentado, las evidencias y los comandos de lectura para comprobar el despliegue.

La especificación académica está en [proyecto Bigdata.pdf](proyecto%20Bigdata.pdf). Consulta la [guía de implementación y verificación](GUIA_BIGDATA.md) antes de diseñar, desplegar o preparar la entrega. La habilidad del proyecto está en [`.agents/skills/proyecto-bigdata/SKILL.md`](.agents/skills/proyecto-bigdata/SKILL.md).

## Inventario de máquinas virtuales

El usuario asignó las IP a las VM. Los roles de la última columna son la arquitectura requerida por el PDF y describen el despliegue previsto.

| VM | IP | Puerto SSH | Usuario SSH | Responsabilidades |
| --- | --- | --- | --- | --- |
| VM1 | `26.198.56.191` | `2222` | `kevin` | HDFS NameNode y DataNode, YARN ResourceManager y NodeManager, Kafka broker 1, MinIO, PostgreSQL, Hive Metastore, Trino Coordinator y Apache Superset |
| VM2 | `26.114.70.108` | `2222` | `logan` | HDFS DataNode, YARN NodeManager, Kafka broker 2 y Trino Worker |
| VM3 | `26.32.88.239` | `4444` | `ubuntu` | HDFS DataNode, YARN NodeManager, Kafka broker 3 y Trino Worker |

## Estado observado el 28 de noviembre de 2026

- **VM1**. Inicio de sesión confirmado. El servidor se identificó como `ubuntuserver` con Ubuntu 26.04 LTS. Windows alcanzó la dirección mediante la interfaz de Radmin VPN.
- **VM2**. Inicio de sesión confirmado en el nuevo intento. El servidor se identificó como `vm2` con Ubuntu 22.04.5 LTS.
- **VM3**. Inicio de sesión confirmado en el nuevo intento. El servidor se identificó como `vm3` con Ubuntu 26.04 LTS.
- Docker Compose y los servicios del clúster se comprobaron en las tres VM. El manual documenta cómo abrir desde Windows las interfaces de Superset, MinIO, HDFS, YARN y Trino.

## Estado observado el 29 de noviembre de 2026

- Las tres VM respondieron por SSH y los servicios de Docker del proyecto estaban activos. VM3 reportó 4 CPU lógicas y 3.398 MiB de RAM después de la ampliación.
- HDFS y YARN registraron las tres VM. Trino mostró el coordinador y los dos trabajadores activos. Kafka confirmó las tres réplicas sincronizadas en cada partición de `academico.eventos`. [Verificación del clúster](evidencias/30-cluster-defensa.txt)
- Los cuatro dashboards quedaron publicados y verificados en el navegador. Cada uno muestra dos KPI, tres gráficos, su propósito y la tabla Gold que consulta por Trino. [Verificación de Superset](evidencias/31-superset-tableros.txt)

Actualiza este registro con la fecha y la evidencia cuando un acceso o una asignación cambien. Mantén las credenciales fuera de los archivos del proyecto y de las evidencias. Los puertos de esta tabla son de administración SSH. Los servicios del clúster requieren su propio mapa de puertos y pruebas entre nodos.

## Estado observado el 30 de noviembre de 2026

- Las tres VM respondieron por SSH. Se comprobaron 10 servicios Compose en VM1 y 4 en cada worker, las interfaces de cada nodo, tres DataNodes, tres NodeManagers y tres nodos Trino activos. Kafka informó ISR con los tres brokers en cada partición. [Verificación actual](docs/VERIFICACION_ENTREGA.md)
- Se reactivó Structured Streaming desde el checkpoint existente después del reinicio. El microlote 3 procesó 40 mensajes pendientes. Los conteos observados fueron 341.547 mensajes Bronze, 199.408 eventos únicos Silver y 116 filas Gold por ventana.
- Las diez consultas se ejecutaron desde VM2 y los veinte elementos de los cuatro dashboards devolvieron datos. Se guardó una exportación nativa de Superset y dos muestras Parquet con metadatos Iceberg en la carpeta local.
- Spark Pi terminó en YARN con SUCCEEDED en la aplicación `application_1796074249483_0001`. El informe actual documenta tres diferencias menores entre las fuentes locales y las copias desplegadas.
- El [índice principal](README.md) ubica los trece entregables en Windows y Ubuntu. Los registros de esta revisión usan el prefijo `evidencias/35-entrega-`.

## Flujo continuo observado el 1 de diciembre de 2026

- Se desplegaron los servicios `generador` y `streaming` con el complemento `infra/compose.en-vivo.yml` en VM1. Ambos usan reinicio `unless-stopped` y el lector retoma el checkpoint existente.
- Faker genera aproximadamente dos eventos académicos por segundo sobre inscripciones existentes y repite uno de cada veinte para demostrar deduplicación.
- Spark publica `iceberg.gold.actividad_minuto` y Superset tiene un quinto tablero, `academico-en-vivo`, con cuatro KPI y tres gráficos. Su dataset virtual muestra los últimos quince minutos y se refresca cada treinta segundos.
- En el navegador se comprobaron tres rondas automáticas de siete consultas, todas exitosas, con 972, 1.029 y 1.087 eventos visibles. VM2 y VM3 leyeron mensajes nuevos. [Operación y evidencias](GUIA_STREAMING_CONTINUO.md)
- Comandos de VM1 desde el proyecto: `bash infra/en-vivo.sh iniciar`, `estado`, `detener` y `tablero`. La acción detener para el productor y deja al lector completar los pendientes.
- El manual de instalación quedó actualizado con el flujo permanente y el quinto dashboard. Se inicializó Git local en main y se añadió el [mapa del repositorio](docs/ESTRUCTURA_DEL_REPOSITORIO.md), su inventario y el verificador público. [Validación documental](evidencias/40-manual-y-repositorio.json)
- El usuario indicó el repositorio GitHub [kzapanacabrera/big_data_proyecto](https://github.com/kzapanacabrera/big_data_proyecto.git) como destino del proyecto. El remoto se llama `origin` y la rama de trabajo es `main`. [Preparación de la publicación](evidencias/41-preparacion-github.json)

## Preparación obligatoria antes del despliegue

Cuando el usuario indique que se inicie el despliegue, crea una carpeta dedicada al proyecto en cada VM. Registra y detén los contenedores Docker que estén activos en VM1, VM2 y VM3, conservando sus contenedores, imágenes y volúmenes. Revisa los puertos ocupados y planifica las asignaciones de las tres máquinas antes de instalar y levantar los servicios del proyecto con Docker Compose. Sigue la [secuencia de despliegue](GUIA_BIGDATA.md#1-conectividad-y-despliegue) para las comprobaciones.

## Dominio y decisiones pendientes

El dominio elegido es **Sistema académico**. Abarca estudiantes, inscripciones, materias, calificaciones, asistencia, retención y rendimiento académico. La primera fuente es el conjunto sintético de [Faker](academico/generar.py). Los esquemas de origen están en el generador y las transformaciones están en los scripts Spark. Usa este inventario como fuente del mapeo y conserva un archivo Docker Compose por VM.

## Puesta en marcha

- Carpeta remota del proyecto por VM dentro de la cuenta SSH correspondiente: `~/bigdata-academico`.
- Cada VM tenía cero contenedores Docker activos antes del despliegue. Docker Engine 29.1.3 y Compose 2.40.3 se comprobaron mediante un contenedor de prueba en las tres VM. Docker se instaló en VM3.
- Red privada del clúster autorizada el 28 de noviembre de 2026. VM1 usa `10.77.36.11`, VM2 `10.77.36.12` y VM3 `10.77.36.13`. Los servicios entre nodos usan estas direcciones. SSH de administración conserva las direcciones y puertos de la tabla.
- El generador usa Faker 40.63.0 y una semilla fija. La primera ejecución validada produjo 720 estudiantes, 48 materias, 4 periodos, 7.384 inscripciones y 199.368 eventos únicos. Los datos están en `datos/bronze` dentro del proyecto local y de VM1.
- PostgreSQL, MinIO y Hive Metastore están activos en VM1. Se comprobaron los siete objetos Bronze en MinIO mediante SHA-256. HDFS registra tres DataNodes y YARN registra tres NodeManagers.
- Trino verificó el coordinador y los dos trabajadores en estado activo. El coordinador respondió a una consulta de nodos y a una consulta del catálogo Iceberg.
- El quorum Kafka y los tres brokers respondieron. Las tres particiones de `academico.eventos` tenían tres réplicas sincronizadas en la comprobación.
- Se publicaron y leyeron 199.368 eventos únicos en Kafka. Spark publicó cinco tablas Silver y cinco datasets Gold en Iceberg, y Trino confirmó 199.368 filas en `iceberg.silver.eventos`.
- Se usa Hive Metastore 4.0.0 con S3A para la compatibilidad del cliente Spark. PostgreSQL conserva el catálogo inicial de Hive 4.0.1 en su base original y usa `metastore_compat` para el catálogo actual.
- Structured Streaming procesó 341.487 mensajes de Kafka y dejó 199.368 eventos únicos y 108 ventanas Gold. Trino ejecutó las diez consultas analíticas desde VM2. Superset publicó cuatro dashboards y verificó que cada uno devolviera datos de Trino.
- En la prueba de defensa, los cuatro dashboards cargaron en el navegador antes de publicar 10 mensajes nuevos. El microlote 1 dejó 8 eventos únicos y añadió dos filas para la ventana de prueba en Gold. Las capas se verificaron con Trino.
- Tras el reinicio de VM1, se detuvieron los cuatro contenedores antiguos de Hadoop que habían vuelto a iniciar. Su política `unless-stopped` permite que se mantengan detenidos en el siguiente arranque. El proyecto recuperó los puertos de HDFS y YARN, y Streaming retomó el punto de control del microlote 1.
- YARN volvió a registrar las tres VM después de ajustar el umbral de disco de VM1. El NodeManager de VM1 conserva un mínimo de 3.072 MB de espacio libre para operar.
- Spark Pi terminó en YARN con estado `SUCCEEDED` y progreso del 100 %. La aplicación `application_1795907958005_0001` tuvo el ApplicationMaster en VM2 y el ejecutor en VM1.
- El ETL académico `application_1795911478566_0001` terminó en YARN con `SUCCEEDED`. Spark confirmó 81 tareas exitosas en VM1 y 11 en VM2 y publicó las cinco tablas Silver y los cinco datasets Gold.
- VM1 tuvo un bloqueo temporal durante un intento de compilación de MinIO. Recuperó SSH por sí sola antes de reiniciarla. El despliegue de MinIO usa el binario oficial verificado por SHA-256.
- Guarda las pruebas y capturas de cada etapa en [evidencias](evidencias/README.md).
