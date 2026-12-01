# Contexto para continuar el proyecto Big Data académico

**Repositorio GitHub** · [kzapanacabrera/big_data_proyecto](https://github.com/kzapanacabrera/big_data_proyecto), remoto `origin` y rama `main`. Antes de modificar código comprueba el estado local y el historial de Git.

**Última verificación operativa documentada** · 1 de diciembre de 2026. Se activó un generador permanente con Faker, un lector Spark recuperable y un quinto tablero Superset con actualización automática. La [guía del flujo continuo](GUIA_STREAMING_CONTINUO.md) documenta los dos servicios Docker, las capas y las tres rondas del navegador. Para iniciar o detener la generación desde VM1 se usa `bash infra/en-vivo.sh iniciar|detener`, desde la carpeta del proyecto. El [índice principal](README.md) localiza los entregables y el [informe anterior](docs/VERIFICACION_ENTREGA.md) conserva la prueba del ETL sobre YARN. Las secciones siguientes describen la implementación original. Comprueba el estado de los servicios al retomar.

## Mensaje para pegar en el nuevo chat

**Documentación actualizada el 1 de diciembre.** El [manual de instalación](GUIA_INSTALACION_PASO_A_PASO.md) integra el flujo permanente y el quinto dashboard. La [guía completa de demostración](GUIA_DEMOSTRACION_COMPLETA.md) ordena los comandos por VM y los accesos. El [mapa del repositorio](docs/ESTRUCTURA_DEL_REPOSITORIO.md) explica el Git local, las rutas, el inventario público y la comprobación con `python scripts/verificar_repositorio.py`. Después de cambiar archivos revisa y actualiza el inventario.

> Continúa mi proyecto Big Data de sistema académico. Lee esta guía de traspaso y usa como referencia el PDF, la memoria del proyecto y las evidencias que se indican aquí. Ya existe un clúster con tres VM. Trabaja sobre el despliegue existente, conserva sus datos y documenta los pasos importantes con capturas reales en mi carpeta. Distingue los resultados históricos de lo que compruebes en esta sesión. Si la tarea requiere acceso a las VM, empieza con las comprobaciones de lectura. Si sólo tienes archivos adjuntos, indica qué puedes verificar con ellos. Mi siguiente tarea es: **[escribe aquí el cambio o la prueba que necesitas]**.

**Cómo pasarlo.** Si la IA trabaja en este equipo, abre como proyecto `C:\Users\KEVIN ZAPANA\Desktop\big_data_proy` y dale el mensaje anterior. Si está en otro chat sin acceso a tu disco, adjunta este archivo. Para revisar la entrega, añade el [PDF original](proyecto%20Bigdata.pdf), la [guía de la rúbrica](GUIA_BIGDATA.md) y las evidencias del criterio que vaya a revisar. Para modificar código, adjunta también los scripts de la sección 4 que correspondan a esa tarea. Una ruta del escritorio orienta a la IA, pero sólo puede leer los archivos que tenga disponibles. Mantén las claves privadas y los archivos de secretos en sus máquinas.

## 1. Qué pidió Kevin y qué se entregó

El dominio es un **sistema académico** con estudiantes, inscripciones, materias, calificaciones, asistencia, retención y rendimiento. Kevin pidió datos realistas generados con Faker de Python, una carpeta por VM, despliegue ordenado con Docker Compose, revisión de puertos y evidencias de cada etapa. Para Superset pidió tableros presentables para tomar decisiones, con KPI y al menos tres gráficos por tablero. La especificación académica exige tres máquinas, flujo Bronze → Silver → Gold, al menos 100.000 eventos, cinco datasets Gold, diez consultas SQL y cuatro dashboards. [Requisitos y entregables](GUIA_BIGDATA.md) · [Memoria y decisiones](AGENTS.md)

## 2. Máquinas y acceso

| Máquina | SSH administrativo desde Windows | IP para servicios | Proyecto en Ubuntu | Responsabilidades |
| --- | --- | --- | --- | --- |
| VM1 · `ubuntuserver` | `ssh -p 2222 kevin@26.198.56.191` | `10.77.36.11` | `/home/kevin/bigdata-academico` | NameNode y DataNode, ResourceManager y NodeManager, Kafka broker 1, MinIO, PostgreSQL, Hive Metastore, Trino Coordinator y Superset. Desde aquí se lanzan las aplicaciones Spark. |
| VM2 · `vm2` | `ssh -p 2222 logan@26.114.70.108` | `10.77.36.12` | `/home/logan/bigdata-academico` | DataNode, NodeManager, Kafka broker 2 y Trino Worker. Aquí también se probó el cliente de las diez consultas. |
| VM3 · `vm3` | `ssh -p 4444 ubuntu@26.32.88.239` | `10.77.36.13` | `/home/ubuntu/bigdata-academico` | DataNode, NodeManager, Kafka broker 3 y Trino Worker. El acceso local a Docker puede necesitar `sudo`. |

El acceso administrativo se hizo por Radmin VPN. Los servicios se comunican por enlaces SSH privados entre las `10.77.36.x`. El proyecto Compose se llama `bigdata-academico` y tiene [un archivo para VM1](infra/compose.vm1.yml), [otro para VM2](infra/compose.vm2.yml) y [otro para VM3](infra/compose.vm3.yml). Los secretos de servicios se gestionan en `infra/.env` de VM1 y los workers reciben sus variables de MinIO en `infra/.env.trino`. Usa el acceso autorizado de la sesión. Mantén sus valores fuera del chat, las capturas y el repositorio. [Red y almacenamiento](infra/README.md#red-y-componentes)

## 3. Estado demostrado y resultados de referencia

| Componente | Qué quedó demostrado | Evidencia |
| --- | --- | --- |
| Infraestructura | Tres DataNodes vivos y tres NodeManagers registrados. Una réplica del bloque HDFS de prueba en cada VM. Kafka KRaft con tres brokers y tres réplicas sincronizadas en cada partición. Trino con un coordinador y dos workers activos. | [Clúster](evidencias/30-cluster-defensa.txt) · [Prueba individual de los nodos](evidencias/33-verificacion-por-vm.txt) |
| Archivos Bronze | Faker 40.63.0, semilla `20261128`. Se generaron 720 estudiantes, 48 materias, 4 periodos, 7.384 inscripciones y 199.368 eventos únicos. Se verificó por SHA-256 la copia de los siete archivos en MinIO. | [Manifiesto](datos/bronze/manifiesto.json) · [Hashes](evidencias/12-bronze-minio.txt) |
| ETL de archivos | La aplicación YARN `application_1795911478566_0001` terminó `SUCCEEDED` en 7 min 14 s. Leyó 61.109.684 bytes desde HDFS y publicó cinco tablas Silver y cinco Gold en Iceberg con Parquet y Snappy. Ejecutó 81 tareas en VM1 y 11 en VM2. VM3 estaba registrada en YARN y aportó almacenamiento, replicación Kafka y trabajo SQL. | [Resultado y ejecutores](evidencias/25-etl-academico-yarn.txt) · [Actividad Trino por VM](evidencias/33-verificacion-por-vm.txt) |
| Streaming | Structured Streaming se ejecutó en `local[2]` en VM1 y leyó el Kafka distribuido. La carga inicial procesó 341.487 mensajes brutos, incluidos reintentos. Silver retuvo 199.368 eventos únicos y Gold produjo 108 filas por hora y tipo. | [Conteos iniciales](evidencias/20-streaming-y-sql.txt) |
| Prueba en vivo | Con los cuatro tableros abiertos se publicó el lote `DEF-461afadc4d73`. El microlote 2 registró 10 mensajes en Bronze y 8 eventos únicos en Silver. En esa hora, Gold mostró 4 asistencias con 1 ausencia y 4 calificaciones con media 77,5. | [Prueba del lote](evidencias/32-streaming-defensa-final.txt) |
| Analítica | Las diez consultas se ejecutaron desde VM2 contra Trino. Los cuatro dashboards devolvieron datos y cada uno presentó su propósito, fuente Gold, dos KPI y tres gráficos. | [SQL y resultados](evidencias/20-streaming-y-sql.txt) · [Verificación en navegador](evidencias/31-superset-tableros.txt) |

**Valores de la defensa.** Matrícula mostró 7.384 inscripciones y 5 sedes. Rendimiento mostró 70,8/100 de nota media y 93,1 % de aprobación. Asistencia mostró 24.776 ausencias y 14,0 % de ausentismo. Retención mostró 1.126 continuaciones entre semestres y una tasa del 86,3 %. Los cuatro tableros leen el historial por lotes. La actualización inmediata de un evento nuevo se comprueba en Spark y en `iceberg.gold.indicadores_ventana`. Los valores acumulados de la hora pueden cambiar al repetir una demostración. [Tableros, decisiones y enlaces](GUIA_DEFENSA_POR_VM.md#6-presentar-las-decisiones-en-superset)

## 4. Dónde trabajar según la tarea

| Si te piden… | Empieza aquí | Datos o resultado que debes conservar |
| --- | --- | --- |
| Revisar la consigna o preparar la defensa | [PDF original](proyecto%20Bigdata.pdf), [reglas de trabajo del proyecto](.agents/skills/proyecto-bigdata/SKILL.md), [guía de defensa por VM](GUIA_DEFENSA_POR_VM.md) | Relación entre cada criterio, el comando que lo demuestra y su evidencia |
| Cambiar infraestructura o recuperar un servicio | [Instalación paso a paso](GUIA_INSTALACION_PASO_A_PASO.md), [servicios compartidos](infra/servicios-comunes.yml), [configuración por nodo](infra/nodos) | IP anunciadas, puertos, tres Compose y volúmenes persistentes. Las copias desplegadas están en `~/bigdata-academico/infra` de cada VM |
| Trabajar con datos o Kafka | [Generador Faker](academico/generar.py), [validador](academico/verificar.py), [productor y consumidor](academico/kafka_eventos.py), [generador de lotes de defensa](academico/eventos_defensa.py) | Originales en `datos/bronze` y `s3://bronze/academico/`. El topic es `academico.eventos` |
| Cambiar transformaciones o tablas | [ETL](academico/spark_lotes.py), [streaming](academico/spark_streaming.py), [lanzador](infra/ejecutar-spark-vm1.sh), [reglas y granularidad](academico/README.md) | Entrada HDFS `/academico/defensa/bronze`. Spark usa el catálogo `academico` y Trino lo expone como `iceberg`. Bronze conserva mensaje, partición y offset. Silver deduplica por `evento_id` |
| Revisar SQL o tableros | [Consultas](academico/consultas.sql), [cliente Trino](academico/trino_consultar.py), [definición de los cuatro tableros](academico/dashboards.py) | Las cinco Gold de lotes son `matricula_periodo`, `rendimiento_materia`, `asistencia_periodo`, `retencion_cohorte` y `riesgo_estudiantil`. La sexta es `indicadores_ventana`, de streaming |
| Documentar una nueva prueba | [Índice de evidencias](evidencias/README.md) y [capturas existentes](evidencias/capturas) | En Windows guarda la salida en `evidencias/` y las imágenes reales en `evidencias/capturas/`. Registra fecha, VM, entrada, ID del lote o aplicación y resultado. En cada VM, `auditoria/` contiene registros de ejecución |

## 5. Primera comprobación si la tarea requiere el clúster

**En cada terminal SSH**, identifica la máquina y sus contenedores. En VM3 usa `sudo docker ps` si Docker lo requiere. El filtro lista los servicios de Compose. El lector de streaming se comprueba aparte porque se inició con `docker run`.

```bash
cd ~/bigdata-academico
hostname
pwd -P
systemctl is-active bigdata-interfaces bigdata-tunel
docker ps --filter label=com.docker.compose.project=bigdata-academico --format 'table {{.Names}}\t{{.Status}}'
```

**En VM1**, las siguientes lecturas comprueban los nodos reconocidos, las réplicas Kafka, la respuesta de Gold y Superset y la presencia del lector continuo.

```bash
cd ~/bigdata-academico
docker exec -e HADOOP_HOME=/opt/hadoop -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf bigdata-academico-namenode-1 /opt/hadoop/bin/hdfs dfsadmin -report | grep -E 'Live datanodes|^Name:'
docker exec -e HADOOP_HOME=/opt/hadoop -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf bigdata-academico-resourcemanager-1 /opt/hadoop/bin/yarn node -list -states RUNNING
docker exec bigdata-academico-kafka-1 /opt/kafka/bin/kafka-topics.sh --bootstrap-server 10.77.36.11:9092 --describe --topic academico.eventos
python3 academico/trino_consultar.py --sql 'SELECT node_id, coordinator, state FROM system.runtime.nodes ORDER BY node_id'
python3 academico/trino_consultar.py --sql 'SELECT sum(inscripciones) AS inscripciones FROM iceberg.gold.matricula_periodo'
curl -fsS -o /dev/null -w 'Superset HTTP %{http_code}\n' http://127.0.0.1:8090/health
docker ps --filter name=bigdata-academico-streaming --format '{{.Names}} {{.Status}}'
```

Espera tres DataNodes, tres NodeManagers, tres IDs en `Isr` por partición, tres nodos Trino activos, 7.384 inscripciones para la generación original y HTTP 200 de Superset. Si hace falta el streaming y el lector está detenido, sigue el paso 10 del manual y reutiliza `~/bigdata-academico/estado/streaming`. Tras un reinicio de VM1, el registro de YARN de una aplicación terminada puede haber caducado. Su evidencia se conserva en Windows y sus eventos, en HDFS bajo `/academico/defensa/eventos-spark`. [Arranque del lector](GUIA_INSTALACION_PASO_A_PASO.md#10-procesar-kafka-con-spark-structured-streaming)

**Para mostrar interfaces**, abre desde PowerShell el túnel SSH de la sección 2 de la guía de defensa. En esa configuración, Windows usa `18090` para Superset, `19001` para MinIO, `19870` para HDFS, `18088` para YARN, `18080` para Trino y `14040` para Spark mientras el lector esté activo. La misma guía tiene los enlaces individuales de cada VM y la secuencia para una demostración con diez eventos nuevos. [Túnel y enlaces](GUIA_DEFENSA_POR_VM.md#2-cómo-abrir-las-interfaces-desde-windows) · [Prueba con eventos nuevos](GUIA_DEFENSA_POR_VM.md#7-demostración-de-streaming-con-un-lote-nuevo)

## 6. Decisiones que conviene conservar

- **Preparación inicial y mantenimiento.** La instrucción de Kevin de detener contenedores se cumplió al preparar el despliegue. `infra/preparar-vm.sh` detiene todos los contenedores activos del host. Resérvalo para una reconstrucción acordada. En una revisión del proyecto en uso empieza por las lecturas anteriores y limita cualquier reparación al servicio afectado. [Secuencia original](GUIA_INSTALACION_PASO_A_PASO.md#2-preparar-los-hosts-reservar-los-puertos-e-instalar-docker)
- **Reinicio de VM1.** Cuatro contenedores Hadoop antiguos llegaron a ocupar los puertos del proyecto. Quedaron detenidos con política `unless-stopped`. El NodeManager de VM1 requiere al menos 3.072 MiB libres en disco. Comprueba nombres, puertos y espacio antes de actuar. [Recuperación de VM1](evidencias/28-recuperacion-vm1.txt)
- **Capacidad de VM3.** Después de ampliarla, el invitado reportó 4 CPU lógicas y 3.398 MiB de RAM. La asignación configurada a YARN seguía en 256 MiB y 1 vcore. Los registros mostraron bloqueos de CPU y el diagnóstico dejó abierta la causa del apagado. [Configuración YARN de VM3](infra/nodos/vm3.env) · [Diagnóstico](evidencias/29-diagnostico-vm3.txt)
- **Compatibilidad.** Se usaron Hadoop 3.4.2, Kafka 4.1.1, Spark 3.5.8, Iceberg 1.9.2, Trino 484 y Superset 5.0.0. Hive Metastore 4.0.0 utiliza `metastore_compat` en PostgreSQL. El ETL en YARN distribuye Java 11 para los ejecutores. El modo de lanzamiento para acreditar distribución es `lotes-yarn`. [Instalación y versiones](GUIA_INSTALACION_PASO_A_PASO.md)
- **Continuidad de los datos.** Conserva los volúmenes, los archivos originales y el checkpoint. Para otra defensa publica un lote nuevo identificable, abre los cuatro tableros y comprueba su paso por Bronze, Silver y Gold. Cuando cambie un rol, una ruta o un resultado, actualiza `AGENTS.md` y enlaza la evidencia nueva para la próxima sesión.
