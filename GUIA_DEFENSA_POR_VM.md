# Defensa del sistema académico en las tres VM

**Empieza en Windows.** Abre una terminal para el túnel de la sección 2 y una terminal SSH por máquina. En Ubuntu, ejecuta los bloques Bash en orden dentro de la misma sesión de cada VM. Las secciones 1 a 6 consultan el despliegue existente. La sección 7 publica diez mensajes si quieres hacer una demostración nueva. Para reconstruir el sistema desde cero, usa la [guía de instalación](GUIA_INSTALACION_PASO_A_PASO.md).

**Acceso rápido** · [Interfaces y túnel de Windows](#2-cómo-abrir-las-interfaces-desde-windows) · [Servicios por máquina](#3-identificar-cada-máquina-y-los-servicios-que-ejecuta) · [Pruebas del clúster](#4-ver-el-clúster-completo-desde-vm1) · [Del CSV a Gold](#5-seguir-los-datos-de-origen-a-gold-y-ejecutar-el-sql) · [Dashboards](#6-presentar-las-decisiones-en-superset) · [Lote en vivo](#7-demostración-de-streaming-con-un-lote-nuevo) · [Rúbrica](#8-cierre-según-la-rúbrica)

## 1. Dónde está el proyecto

| Máquina | Desde PowerShell | Carpeta dentro de Ubuntu | Red del clúster |
| --- | --- | --- | --- |
| VM1 · `ubuntuserver` | `ssh -p 2222 kevin@26.198.56.191` | `/home/kevin/bigdata-academico` | `10.77.36.11` |
| VM2 · `vm2` | `ssh -p 2222 logan@26.114.70.108` | `/home/logan/bigdata-academico` | `10.77.36.12` |
| VM3 · `vm3` | `ssh -p 4444 ubuntu@26.32.88.239` | `/home/ubuntu/bigdata-academico` | `10.77.36.13` |

**Windows.** Abre `C:\Users\KEVIN ZAPANA\Desktop\big_data_proy`. En `infra` están los tres Compose y configuraciones, en `academico` el código y SQL, en `datos\bronze` las fuentes y en `evidencias\capturas` las imágenes para proyectar. [Diagrama de infraestructura](infra/README.md#topología-de-las-máquinas-virtuales) · [Índice de evidencias](evidencias/README.md)

**VirtualBox.** En el anfitrión Windows revisado, la VM activa con el reenvío SSH 2222 → 22 se llama `Ubuntu Server clonar`. Su configuración está en `C:\Users\KEVIN ZAPANA\VirtualBox VMs\Ubuntu Server clonar\Ubuntu Server clonar.vbox`. Su disco activo SATA 0 está en `Snapshots\{0fbb2500-bce7-4eb6-b936-eabd10423204}.vdi` dentro de esa carpeta y SATA 1 apunta a `D:\disco_externo.vdi`. La instantánea activa puede cambiar. Para VM2 y VM3 se comprobó la ruta dentro de Ubuntu. La ruta de su disco virtual se consulta en el **equipo anfitrión de cada una** desde VirtualBox → Configuración → Almacenamiento → disco seleccionado → Ubicación. El siguiente bloque también identifica los discos conectados en un anfitrión Windows con VirtualBox.

```powershell
$vbox = Join-Path $env:ProgramFiles 'Oracle\VirtualBox\VBoxManage.exe'
& $vbox list runningvms
# Introduce el nombre que aparece en la línea de la máquina de ese anfitrión.
$vm = Read-Host 'Nombre exacto en VirtualBox'
& $vbox showvminfo $vm --machinereadable | Select-String 'CfgFile=|LogFldr=|\.vdi"|\.vmdk"|\.vhd"'
```

**Ubicaciones dentro del despliegue.** Las rutas relativas de la tabla parten de la carpeta Ubuntu de la VM indicada. La ruta `s3a://` identifica objetos de MinIO y la ruta `hdfs://` identifica bloques gestionados por Hadoop.

| Qué mostrar | Dónde se encuentra | Qué se ve |
| --- | --- | --- |
| Definición de cada nodo | En cada VM, `infra/compose.vmN.yml`, `infra/nodos/vmN.env` y `infra/servicios-comunes.yml`, sustituyendo N por 1, 2 o 3 | Servicios, ID del broker, IP, memoria YARN y puertos |
| Configuración cargada | Cada VM, `infra/trino/config/{config.properties,node.properties,catalog/iceberg.properties}`. Hadoop genera `/tmp/academico-hadoop-conf` dentro de cada contenedor Hadoop | Coordinador, workers, catálogo Iceberg y direcciones Hadoop |
| Archivos originales | VM1, `datos/bronze/` y MinIO `s3://bronze/academico/` | Cinco CSV, `eventos.jsonl` y `manifiesto.json` |
| Entrada del ETL y registro de tareas | HDFS `hdfs://10.77.36.11:8020/academico/defensa/bronze` y `/academico/defensa/eventos-spark` | Seis archivos de entrada y eventos de ejecución Spark |
| HDFS y YARN en disco | Volúmenes Docker `hdfs-name` (VM1), `hdfs-data` y `yarn-data` (las tres). En los contenedores, `/project-data/namenode`, `/project-data/datanode` y `/project-data/nodemanager` | Metadatos del NameNode, bloques locales, trabajo y registros del NodeManager |
| Eventos replicados | Volumen `kafka` de cada VM → `/var/lib/kafka/data` en el broker | Directorios de particiones del topic `academico.eventos` |
| Lakehouse | VM1, volumen `bigdata-academico_minio` → `/data` en MinIO. En este host se verificó `/var/lib/docker/volumes/bigdata-academico_minio/_data` | Buckets Bronze, Silver y Gold. En cada tabla Iceberg se distinguen archivos de datos y metadatos |
| Catálogo y visualización | VM1, volumen `postgres` → `/var/lib/postgresql/data`. Volumen `superset` → `/app/superset_home` | Base `metastore_compat` de Hive y metadatos de los tableros de Superset |
| Streaming y pruebas | VM1, `estado/streaming` → `/checkpoint` en el contenedor. En `auditoria/` están los registros, incluido `streaming-defensa-final.log` | Avance por microlote, offsets y commits. Windows conserva las evidencias seleccionadas |

Para resolver la ubicación exacta de un volumen en **cada** VM, usa el siguiente bloque después de definir `d` en la sección 3. Docker muestra la ruta física vigente en ese host.

```bash
d info --format '{{.DockerRootDir}}'
d volume ls --filter label=com.docker.compose.project=bigdata-academico
d volume inspect bigdata-academico_hdfs-data --format '{{.Name}} -> {{.Mountpoint}}'
d inspect bigdata-academico-datanode-1 --format '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}'
findmnt -T "$PWD"
```

## 2. Cómo abrir las interfaces desde Windows

Con la VPN conectada, pega **todo el bloque** en una ventana de PowerShell. Se autentica contra VM1 y usa su red privada para llegar a las tres máquinas. Deja esa ventana abierta durante la exposición. Los puertos locales se eligieron para poder ver los tres nodos simultáneamente y convivir con los reenvíos de VirtualBox. Cierra el túnel con `Ctrl+C` al terminar.

```powershell
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=20 -p 2222 `
  -L 127.0.0.1:18090:127.0.0.1:8090 `
  -L 127.0.0.1:19001:127.0.0.1:9001 `
  -L 127.0.0.1:19870:10.77.36.11:9870 `
  -L 127.0.0.1:18088:10.77.36.11:8088 `
  -L 127.0.0.1:18080:10.77.36.11:8080 `
  -L 127.0.0.1:14040:10.77.36.11:4040 `
  -L 127.0.0.1:19864:10.77.36.11:9864 `
  -L 127.0.0.1:18042:10.77.36.11:8042 `
  -L 127.0.0.1:29864:10.77.36.12:9864 `
  -L 127.0.0.1:28042:10.77.36.12:8042 `
  -L 127.0.0.1:28080:10.77.36.12:8080 `
  -L 127.0.0.1:39864:10.77.36.13:9864 `
  -L 127.0.0.1:38042:10.77.36.13:8042 `
  -L 127.0.0.1:38080:10.77.36.13:8080 kevin@26.198.56.191
```

| VM | Bloques HDFS del nodo | Recursos YARN del nodo | Identidad Trino |
| --- | --- | --- | --- |
| VM1 | [DataNode 1](http://127.0.0.1:19864/datanode.html) | [NodeManager 1](http://127.0.0.1:18042/node) | [Coordinador](http://127.0.0.1:18080/v1/info) |
| VM2 | [DataNode 2](http://127.0.0.1:29864/datanode.html) | [NodeManager 2](http://127.0.0.1:28042/node) | [Worker 2](http://127.0.0.1:28080/v1/info) |
| VM3 | [DataNode 3](http://127.0.0.1:39864/datanode.html) | [NodeManager 3](http://127.0.0.1:38042/node) | [Worker 3](http://127.0.0.1:38080/v1/info) |

En DataNode enseña la información del volumen. En NodeManager señala `NodeHealthStatus`, la memoria física y los vcores asignados a contenedores. Las tres páginas mostraron un nodo saludable. [Captura VM1](evidencias/capturas/33-vm1-nodemanager.png) · [Captura VM2](evidencias/capturas/33-vm2-nodemanager.png) · [Captura VM3](evidencias/capturas/33-vm3-nodemanager.png)

La última columna devuelve JSON con `nodeId`, `state` y `coordinator`. Los tres respondieron `ACTIVE`, con `true` en VM1 y `false` en VM2 y VM3. Los enlaces se probaron por HTTP desde Windows el 29 de noviembre de 2026. Para saltar a otro nodo desde una consola central, usa los enlaces de esta tabla si la interfaz ofrece una IP privada. [Comprobaciones por nodo](evidencias/33-verificacion-por-vm.txt)

| Interfaz central alojada en VM1 | Qué abrir y qué explicar |
| --- | --- |
| [NameNode](http://127.0.0.1:19870/dfshealth.html#tab-datanode) y [explorador HDFS](http://127.0.0.1:19870/explorer.html#/academico/defensa/bronze) | Tres DataNodes vivos y seis entradas del ETL. El manifiesto queda en MinIO. |
| [Nodos YARN](http://127.0.0.1:18088/cluster/nodes) y [aplicaciones](http://127.0.0.1:18088/cluster/apps) | Localiza los tres NodeManagers y busca `Academico-Bronze-Silver-Gold`. El historial de una ejecución anterior también está en la evidencia 25. |
| [MinIO](http://127.0.0.1:19001/) | En el navegador de objetos abre `bronze → academico` y después `gold → academico → matricula_periodo → data`. La cuenta de esta instalación corresponde a `MINIO_ROOT_USER` de VM1. |
| [Trino](http://127.0.0.1:18080/ui/) | Abre el detalle de una consulta para enseñar sus etapas y trabajadores. Si solicita un usuario, usa `academico`. Para escribir SQL usa el cliente de la sección 5 o SQL Lab de Superset. |
| [Spark Structured Streaming](http://127.0.0.1:14040/StreamingQuery/) | Mientras el proceso esté activo, abre la consulta y enseña el progreso de los microlotes. |
| [Superset](http://127.0.0.1:18090/) | Inicia sesión como `academico` y abre los cuatro enlaces de la sección 6. Las claves de acceso se administran en `infra/.env` de VM1. |

Para Kafka usa el cliente del broker, para PostgreSQL usa `psql` y para Hive consulta el catálogo por Trino. Las pruebas correspondientes están en las secciones 4 y 5. Si SSH indica `Address already in use`, comprueba si el túnel ya funciona abriendo un enlace. Si otra aplicación ocupa un puerto, cambia únicamente el **primer** número después de `127.0.0.1:` en esa línea y usa el nuevo número en el navegador.

## 3. Identificar cada máquina y los servicios que ejecuta

En las tres terminales SSH, ejecuta este bloque. Define `d` como acceso a Docker con los permisos locales disponibles. Conserva la misma terminal para las pruebas posteriores.

```bash
cd ~/bigdata-academico
if docker ps -q >/dev/null 2>&1; then d() { docker "$@"; }; else d() { sudo docker "$@"; }; fi
hostname
pwd -P
ip -br -4 addr show lo
systemctl is-active bigdata-interfaces bigdata-tunel
d ps --filter label=com.docker.compose.project=bigdata-academico --format 'table {{.Names}}\t{{.Status}}'
```

| VM | Servicios Compose esperados | Responsabilidad que debes explicar |
| --- | --- | --- |
| VM1 | `namenode`, `datanode`, `resourcemanager`, `nodemanager`, `kafka`, `minio`, `postgres`, `hive-metastore`, `trino`, `superset` | Coordina HDFS y YARN, también almacena bloques y aporta ejecución. Recibe eventos como broker 1. MinIO guarda archivos, Hive cataloga las tablas usando PostgreSQL, Trino reparte SQL y Superset presenta las decisiones. |
| VM2 | `datanode`, `nodemanager`, `kafka`, `trino` | Almacena bloques, aporta recursos, replica eventos como broker 2 y ejecuta tareas SQL como worker. El registro del ETL le atribuye 11 tareas Spark exitosas. |
| VM3 | `datanode`, `nodemanager`, `kafka`, `trino` | Almacena bloques, registra recursos, replica eventos como broker 3 y participa como worker Trino. En el ETL registrado, los ejecutores trabajaron en VM1 y VM2. |

**Prueba local en cada VM.** Identifica el nodo en el `case`, comprueba los puertos, consulta su rol Trino y muestra los directorios de bloques y particiones que existen en su propio disco. La lista de servicios anterior filtra por Compose. El proceso de streaming de VM1 se lanza con `docker run` y se comprueba por su nombre en la sección 7.

```bash
case "$(hostname -s)" in ubuntuserver) nodo=vm1 ;; vm2) nodo=vm2 ;; vm3) nodo=vm3 ;; esac
. "infra/nodos/$nodo.env"
printf 'Nodo %s | IP %s | broker %s | memoria YARN %s MiB\n' "$nodo" "$NODE_IP" "$NODE_ID" "$YARN_NODE_MEMORY_MB"
curl -fsS "http://$NODE_IP:8080/v1/info" | python3 -m json.tool
ss -lnt | grep -E ':(9864|9866|8042|9092|9093|8080)\b'
d exec bigdata-academico-datanode-1 ls /project-data/datanode/current
d exec bigdata-academico-kafka-1 sh -c 'ls -d /var/lib/kafka/data/academico.eventos-*'
d exec bigdata-academico-kafka-1 printenv KAFKA_NODE_ID KAFKA_PROCESS_ROLES
```

En VM2 y VM3 muestra `coordinator: false` y su `nodeId` propio. Los brokers imprimen su ID y `broker,controller`. La participación en Kafka se confirma además por las réplicas sincronizadas de la sección 4. Para enseñar actividad SQL de los workers, ejecuta las diez consultas desde VM2 y abre el detalle de una consulta en la UI del coordinador. La asignación de tareas depende de la consulta.

## 4. Ver el clúster completo desde VM1

**HDFS y YARN.** Define las dos funciones en la terminal de VM1 y ejecuta las lecturas. HDFS indica los nodos vivos y sus direcciones `:9866`. `fsck` muestra las ubicaciones reales de los bloques del archivo de verificación. YARN muestra tres registros `RUNNING`. Los archivos temporales de entrada del ETL se cargaron con réplica 1 y el valor por defecto del clúster es 3.

```bash
hdfs_ac() { d exec -i -e HADOOP_HOME=/opt/hadoop -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf bigdata-academico-namenode-1 /opt/hadoop/bin/hdfs "$@"; }
yarn_ac() { d exec -i -e HADOOP_HOME=/opt/hadoop -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf bigdata-academico-resourcemanager-1 /opt/hadoop/bin/yarn "$@"; }
hdfs_ac dfsadmin -report | grep -E 'Live datanodes|^Name:|^Hostname:'
hdfs_ac dfs -ls /academico/defensa/bronze
hdfs_ac dfs -cat /academico/verificacion/lectura.txt
hdfs_ac fsck /academico/verificacion/lectura.txt -files -blocks -locations
yarn_ac node -list -states RUNNING
yarn_ac application -list -appStates FINISHED
```

**ETL distribuido.** Busca el ID `application_1795911478566_0001`. Terminó `FINISHED / SUCCEEDED` en 434.298 ms (7 min 14 s), con 61.109.684 bytes de entrada, 81 tareas exitosas en VM1 y 11 en VM2. VM3 estaba registrada con 256 MiB ofrecidos a YARN. Cada ejecutor del ETL solicitó 1.024 MiB incluyendo sobrecarga. Después de un reinicio, el ResourceManager puede perder la lista histórica. El registro de eventos HDFS y el informe guardado permiten defender la misma ejecución. [Tareas por nodo y tablas publicadas](evidencias/25-etl-academico-yarn.txt) · [Captura de YARN](evidencias/capturas/25-yarn-etl-academico.png)

```bash
yarn_ac application -status application_1795911478566_0001
hdfs_ac dfs -ls /academico/defensa/eventos-spark
```

**Kafka KRaft.** Ejecuta en VM1. En la primera salida señala el líder y los votantes. En la segunda muestra las tres particiones, `ReplicationFactor: 3` y que `Isr` incluye los ID 1, 2 y 3 para cada partición. El orden de los ID y el líder pueden cambiar.

```bash
brokers=10.77.36.11:9092,10.77.36.12:9092,10.77.36.13:9092
kafka_ac() { d exec bigdata-academico-kafka-1 "/opt/kafka/bin/$1" "${@:2}"; }
kafka_ac kafka-metadata-quorum.sh --bootstrap-server "$brokers" describe --status
kafka_ac kafka-topics.sh --bootstrap-server "$brokers" --describe --topic academico.eventos
```

**MinIO, PostgreSQL, Hive y Trino.** Ejecuta en VM1. MinIO y Superset deben responder HTTP 200. La consulta a `"TBLS"` abre la base del catálogo y la consulta a `system.runtime.nodes` debe devolver tres filas activas, con un coordinador. La lectura de una tabla Gold en la siguiente sección prueba el recorrido completo por Hive y MinIO.

```bash
curl -fsS -o /dev/null -w 'MinIO %{http_code}\n' http://127.0.0.1:9000/minio/health/ready
curl -fsS -o /dev/null -w 'Superset %{http_code}\n' http://127.0.0.1:8090/health
d exec bigdata-academico-postgres-1 psql -U hive -d metastore_compat -Atc 'SELECT count(*) FROM "TBLS"'
ss -lnt | grep ':9083'
python3 academico/trino_consultar.py --sql 'SELECT node_id, coordinator, state FROM system.runtime.nodes ORDER BY node_id'
python3 academico/trino_consultar.py --sql 'SELECT node_id, count(*) AS tareas_visibles FROM system.runtime.tasks GROUP BY node_id ORDER BY node_id'
```

La última consulta mostró 1 tarea visible en VM1, 3 en VM2 y 4 en VM3 al tomar la muestra. Los números varían con la carga. Esta consulta permite enseñar actividad de Trino en VM3. El registro del ETL YARN identifica por separado las tareas Spark de aquella ejecución. [Muestra de actividad por nodo](evidencias/33-verificacion-por-vm.txt)

## 5. Seguir los datos de origen a Gold y ejecutar el SQL

En VM1, ejecuta los siguientes comandos. El manifiesto registra 720 estudiantes, 48 materias, cuatro semestres, 7.384 inscripciones, 177.216 asistencias y 22.152 calificaciones como eventos. Los cinco CSV y el JSONL alimentan el ETL. Los siete objetos originales, incluido el manifiesto, se comprobaron por SHA-256. [Prueba de los siete archivos](evidencias/12-bronze-minio.txt)

```bash
cat datos/bronze/manifiesto.json
ls -lh datos/bronze
head -n 1 datos/bronze/eventos.jsonl
sql_ac() { python3 academico/trino_consultar.py --sql "$1"; }
sql_ac "SELECT (SELECT count(*) FROM iceberg.silver.estudiantes) AS estudiantes, (SELECT count(*) FROM iceberg.silver.inscripciones) AS inscripciones, (SELECT count(*) FROM iceberg.silver.eventos) AS eventos"
sql_ac "SELECT table_schema, table_name FROM iceberg.information_schema.tables WHERE table_schema IN ('bronze','silver','gold') ORDER BY 1,2"
sql_ac 'SHOW TABLES FROM iceberg.gold'
sql_ac 'SHOW CREATE TABLE iceberg.gold.matricula_periodo'
sql_ac 'SELECT file_format, file_path FROM iceberg.gold."matricula_periodo$files" LIMIT 2'
sql_ac 'SELECT committed_at, operation FROM iceberg.gold."matricula_periodo$snapshots" ORDER BY committed_at DESC LIMIT 2'
```

En la primera consulta deben aparecer `720 | 7384 | 199368` para las tablas de **lotes**. El cliente presenta hasta cinco filas de ejemplo por consulta y el total de filas. Para ver los seis nombres Gold juntos en este cliente, agrúpalos en una sola fila.

```bash
sql_ac "SELECT array_agg(table_name ORDER BY table_name) FROM iceberg.information_schema.tables WHERE table_schema = 'gold'"
```

| Capa | Qué mostrar y cómo interpretarlo |
| --- | --- |
| Bronze | Archivos en MinIO. `iceberg.bronze.eventos_kafka` conserva el JSON original y su topic, partición y offset. |
| Silver | `estudiantes`, `materias`, `periodos`, `eventos` e `inscripciones` son las cinco tablas del ETL. Spark convierte fechas y números, elimina claves nulas y duplicados, valida notas de 0 a 100 y une los eventos con inscripciones válidas. `eventos_stream` conserva los eventos válidos únicos del flujo Kafka. |
| Gold por lotes | `matricula_periodo` por semestre, sede y carrera. `rendimiento_materia` por semestre, materia y carrera. `asistencia_periodo` por semestre, sede y carrera. `retencion_cohorte` por periodos consecutivos, cohorte, sede y carrera. `riesgo_estudiantil` por estudiante y semestre. |
| Gold en vivo | `indicadores_ventana` resume eventos por hora UTC y tipo. La tabla `$files` de Iceberg muestra la ruta física de los Parquet y `$snapshots` los cambios registrados. El escritor configura Snappy en [Spark por lotes](academico/spark_lotes.py) y [Spark Streaming](academico/spark_streaming.py). |

**Conectar un registro individual con su resultado.** En VM1 toma una inscripción real del CSV, encuéntrala en Silver y muestra su contribución al grupo de matrícula que le corresponde. El valor Gold es el total del grupo.

```bash
inscripcion=$(python3 -c "import csv; print(next(csv.DictReader(open('datos/bronze/inscripciones.csv')))['inscripcion_id'])")
sql_ac "SELECT i.inscripcion_id, i.periodo_id, i.sede, i.carrera_id, g.inscripciones AS total_del_grupo FROM iceberg.silver.inscripciones i JOIN iceberg.gold.matricula_periodo g ON (i.periodo_id,i.sede,i.carrera_id)=(g.periodo_id,g.sede,g.carrera_id) WHERE i.inscripcion_id='$inscripcion'"
```

Con el conjunto entregado, la inscripción `E00002-2025-1-IND001` pertenece a Ingeniería Industrial (IND), La Paz, semestre 2025-1. Aparece en el grupo de **136 inscripciones** de la tabla Gold. [Resultado consultado](evidencias/33-verificacion-por-vm.txt)

**SQL desde VM2.** En `/home/logan/bigdata-academico` ejecuta el bloque. El cliente envía consultas al coordinador de VM1. La consulta 2 usa `LAG` para comparar semestres, la 4 une cada materia con el promedio ponderado de su carrera, la 8 usa una subconsulta para identificar estudiantes de riesgo en el último periodo y la 10 agrega los eventos por día. La última línea debe decir `Consultas ejecutadas: 10`. [Diez preguntas y SQL](academico/consultas.sql) · [Resultados de referencia](evidencias/20-streaming-y-sql.txt)

```bash
cd ~/bigdata-academico
python3 academico/trino_consultar.py --archivo academico/consultas.sql
```

## 6. Presentar las decisiones en Superset

Abre los cuatro enlaces de la tabla. En cada tablero lee primero el propósito y la tabla Gold, después interpreta los dos KPI y termina con la comparación que sustenta la decisión. Los valores proceden de la verificación del 29 de noviembre. [Capturas y resultados de los cuatro tableros](evidencias/31-superset-tableros.txt)

| Tablero | KPI de referencia | Tres gráficos y decisión |
| --- | --- | --- |
| [Matrícula](http://127.0.0.1:18090/superset/dashboard/academico-matricula/) · [captura](evidencias/capturas/31-superset-matricula.png) | 7.384 inscripciones, 5 sedes | Evolución por semestre, inscripciones por sede y por carrera. Usa la concentración de demanda para distribuir cupos y carga docente. |
| [Rendimiento](http://127.0.0.1:18090/superset/dashboard/academico-rendimiento/) · [captura](evidencias/capturas/31-superset-rendimiento.png) | Nota media 70,8/100, aprobación 93,1 % | Evolución de notas, aprobación por carrera y ocho materias con menor aprobación. Prioriza apoyo en las materias rezagadas. |
| [Asistencia](http://127.0.0.1:18090/superset/dashboard/academico-asistencia/) · [captura](evidencias/capturas/31-superset-asistencia.png) | 24.776 ausencias, ausentismo 14,0 % | Evolución, ausentismo por sede y por carrera. Compara tasas para orientar el seguimiento incluso cuando las sedes tienen tamaños distintos. |
| [Retención](http://127.0.0.1:18090/superset/dashboard/academico-retencion/) · [captura](evidencias/capturas/31-superset-retencion.png) | 1.126 continuaciones observadas, retención 86,3 % | Retención al semestre siguiente, por cohorte de ingreso y por sede. Prioriza la reinscripción donde cae la continuidad. El cálculo requiere un semestre posterior observado. |

## 7. Demostración de streaming con un lote nuevo

**VM1.** Mantén los cuatro tableros abiertos. Sus indicadores proceden del ETL histórico. El cambio inmediato del lote nuevo se ve en Spark y en `iceberg.gold.indicadores_ventana`. Comprueba el lector y su último microlote.

```bash
d ps --filter name=bigdata-academico-streaming --format '{{.Names}} {{.Status}}'
d logs --tail 120 bigdata-academico-streaming 2>&1 | grep -E 'STREAMING_ACTIVO|MICROLOTE'
ls -t estado/streaming/commits | head
```

Si falta el proceso, arráncalo una sola vez con el paso 10 de la [guía de instalación](GUIA_INSTALACION_PASO_A_PASO.md). Espera `STREAMING_ACTIVO`. En la misma terminal de VM1 genera un lote identificado de diez mensajes. El generador elige cuatro inscripciones y repite dos eventos para comprobar la deduplicación. Guarda el archivo y su identificador en `auditoria`. Ejecuta el bloque una vez por demostración.

```bash
demo=$(mktemp -d "$PWD/auditoria/demo.XXXXXX")
python3 academico/eventos_defensa.py datos/bronze/inscripciones.csv "$demo/eventos.jsonl" | tee "$demo/resumen.json"
lote=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['lote'])" "$demo/resumen.json")
hora=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['ventana_utc'])" "$demo/resumen.json")
d run --rm --network host -v "$demo:/entrada:ro" bigdata-academico/kafka-cliente:2.12.2 \
  --servidores 10.77.36.11:9092 publicar /entrada/eventos.jsonl
```

Espera a que Kafka confirme **10** y a que Spark complete el microlote. Usa la función `sql_ac` de la sección 5. Repite las lecturas hasta ver las ocho filas únicas y el commit nuevo. En la prueba documentada era el microlote 2. En otra ejecución el número avanza.

```bash
d logs --tail 200 bigdata-academico-streaming 2>&1 | grep 'MICROLOTE' | tail -3
sql_ac "SELECT count(*) AS mensajes FROM iceberg.bronze.eventos_kafka WHERE json_extract_scalar(json,'$.evento_id') LIKE '$lote-%'"
sql_ac "SELECT tipo, count(*) AS unicos FROM iceberg.silver.eventos_stream WHERE evento_id LIKE '$lote-%' GROUP BY tipo ORDER BY tipo"
sql_ac "SELECT inicio, tipo, eventos, ausencias, promedio_nota FROM iceberg.gold.indicadores_ventana WHERE inicio=TIMESTAMP '$hora' ORDER BY tipo"
```

**Qué debe suceder.** Bronze registra 10 mensajes, Silver devuelve 4 asistencias y 4 calificaciones. Ese lote aporta una ausencia y cuatro notas con media 77,5. Gold agrupa **todos** los eventos de la misma hora y tipo. Si ya había eventos en esa hora, el conteo de Gold es acumulado y su media incorpora las otras notas. La primera carga histórica había procesado 341.487 mensajes, incluidos reintentos, para obtener 199.368 eventos únicos y 108 filas de ventana. [Prueba histórica](evidencias/20-streaming-y-sql.txt) · [Prueba con lote nuevo](evidencias/32-streaming-defensa-final.txt) · [Captura de Spark](evidencias/capturas/32-spark-streaming.png)

## 8. Cierre según la rúbrica

| Criterio del PDF | Prueba que se puede presentar | Evidencia guardada |
| --- | --- | --- |
| Infraestructura y Hadoop · 20 puntos | Tres Ubuntu, Compose por nodo, HDFS con tres DataNodes y lectura/escritura, YARN con tres NodeManagers y ETL exitoso distribuido | [Hadoop](evidencias/10-hadoop.txt) · [Clúster](evidencias/30-cluster-defensa.txt) · [ETL](evidencias/25-etl-academico-yarn.txt) |
| Medallion, Iceberg y Parquet · 20 | Origen CSV/JSON y Kafka, reglas Silver, cinco Gold de lotes, ruta Parquet y snapshots accesibles | [Bronze](evidencias/12-bronze-minio.txt) · [Silver y Gold](evidencias/16-spark-lotes.txt) · [Reglas y fuentes](academico/README.md) |
| Kafka, Spark y tiempo real · 20 | Tres brokers KRaft, replicación, productor y consumidor Python, más de 100.000 eventos, deduplicación y ventanas | [Quorum](evidencias/11-kafka.txt) · [Eventos](evidencias/15-publicacion-kafka.txt) · [Microlote](evidencias/32-streaming-defensa-final.txt) |
| Trino y SQL · 15 | Un coordinador, dos workers y diez consultas con JOIN, CTE, agregación, subconsulta, ventanas y análisis temporal | [Roles](evidencias/17-trino.txt) · [SQL y resultados](evidencias/20-streaming-y-sql.txt) |
| Superset · 10 | Cuatro tableros sobre Trino, con propósito, fuente, dos KPI y tres gráficos cada uno | [Comprobación en navegador](evidencias/31-superset-tableros.txt) |
| Documentación, pruebas y defensa · 15 | Arquitectura, scripts, instalación, rendimiento, recursos, repositorio y demostración | [Índice de entregables](GUIA_BIGDATA.md#archivos-para-la-entrega) · [Recursos](evidencias/22-recursos.txt) · [Instalación](GUIA_INSTALACION_PASO_A_PASO.md) |

Para actualizar la medición de recursos en pantalla, ejecuta en **cada VM** `date -u`, `free -h`, `df -h "$PWD"` y `d stats --no-stream`. Anota si el ETL o el streaming estaban procesando entradas en ese instante. La evidencia 22 mide el entorno del 28 de noviembre. VM3 se amplió después a 4 CPU lógicas y 3.398 MiB de RAM. Las pruebas guardadas respaldan los requisitos técnicos de los seis criterios. La puntuación corresponde al evaluador.
