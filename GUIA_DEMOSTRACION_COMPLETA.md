# Demostración completa del sistema académico por máquina

Actualizada el **1 de diciembre de 2026**. Incluye el generador permanente, Structured Streaming y el quinto dashboard con actualización automática. Ejecuta cada bloque en el lugar indicado y conserva abiertas las sesiones SSH.

## 1. Responsabilidad y carpeta de cada VM

| VM | SSH desde Windows | IP del clúster | Carpeta Ubuntu | Responsabilidad |
| --- | --- | --- | --- | --- |
| VM1 | `kevin@26.198.56.191`, puerto `2222` | `10.77.36.11` | `/home/kevin/bigdata-academico` | HDFS NameNode/DataNode, YARN ResourceManager/NodeManager, Kafka 1, MinIO, PostgreSQL, Hive Metastore, Trino Coordinator y Superset. Ejecuta el productor continuo y el lector Spark. |
| VM2 | `logan@26.114.70.108`, puerto `2222` | `10.77.36.12` | `/home/logan/bigdata-academico` | DataNode, NodeManager, Kafka 2 y Trino Worker. Muestra bloques, réplicas, eventos nuevos y consultas SQL. |
| VM3 | `ubuntu@26.32.88.239`, puerto `4444` | `10.77.36.13` | `/home/ubuntu/bigdata-academico` | DataNode, NodeManager, Kafka 3 y Trino Worker. Muestra bloques, réplicas y otra lectura de eventos nuevos. |

Los programas se ejecutan desde la carpeta normal del proyecto. La copia documental para entregar está en `/home/kevin/bigdata-academico/entrega`.

Hay dos recorridos que debes explicar:

- **Por archivos:** Faker → archivos Bronze → HDFS → Spark en YARN → Silver y Gold en Iceberg/MinIO → catálogo Hive → Trino → cuatro dashboards históricos.
- **Continuo:** Faker y productor Python en VM1 → Kafka en las tres VM → Structured Streaming en VM1 → Bronze crudo → Silver validado y sin duplicados → Gold por minuto → Trino → dashboard **Actividad académica en vivo**.

El lector continuo usa `local[2]` en VM1. El ETL por archivos se ejecuta mediante YARN. En la asignación verificada, VM3 ofrece 256 MiB a YARN y cada ejecutor del ETL requiere 1.024 MiB con sobrecarga. Las tareas de la ejecución académica documentada trabajaron en VM1 y VM2. VM3 participa mediante su registro YARN, bloques HDFS, réplicas Kafka y actividad como worker Trino. [Prueba del ETL](evidencias/25-etl-academico-yarn.txt)

## 2. Windows: conectar las terminales y abrir el túnel

### 2.1. Una conexión SSH por VM

Conecta la VPN, enciende las tres VM y abre una pestaña PowerShell por máquina:

```powershell
# Terminal de VM1
ssh -p 2222 kevin@26.198.56.191
```

```powershell
# Terminal de VM2
ssh -p 2222 logan@26.114.70.108
```

```powershell
# Terminal de VM3
ssh -p 4444 ubuntu@26.32.88.239
```

Introduce la contraseña SSH de cada cuenta. Después de autenticarte estarás en Ubuntu y podrás ejecutar los bloques de esa VM.

### 2.2. Cuarta terminal para las interfaces

Si ya tienes el túnel completo abierto, utiliza esa sesión. Para abrirlo desde cero pega este bloque en **PowerShell de Windows**:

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

Después de introducir la contraseña esta ventana normalmente queda sin mostrar una consola Ubuntu. Déjala abierta. Cada acento grave al final de línea indica continuación y debe quedar como último carácter. `Ctrl+C` en esta ventana cierra el túnel.

Las direcciones `127.0.0.1` del navegador corresponden a puertos de tu Windows. SSH los reenvía al servicio y a la VM indicados después del puerto local.

## 3. Windows: entrar a las interfaces paso a paso

### 3.1. Interfaces principales

| Interfaz | Dirección | Qué mostrar |
| --- | --- | --- |
| Superset en vivo | [Actividad académica en vivo](http://127.0.0.1:18090/superset/dashboard/academico-en-vivo/) | Cuatro KPI, tres gráficos y actualización automática cada 30 segundos. |
| MinIO | [Object Browser](http://127.0.0.1:19001/) | Fuentes originales y archivos físicos de las tablas Iceberg. |
| HDFS NameNode | [DataNodes](http://127.0.0.1:19870/dfshealth.html#tab-datanode) | Tres DataNodes en servicio y sus direcciones privadas. |
| Explorador HDFS | [Archivos Bronze](http://127.0.0.1:19870/explorer.html#/academico/defensa/bronze) | Los seis archivos de entrada del ETL. |
| YARN | [Nodes](http://127.0.0.1:18088/cluster/nodes) · [Applications](http://127.0.0.1:18088/cluster/apps) | Tres NodeManagers RUNNING y aplicación Spark con su estado final. |
| Trino | [Consultas SQL](http://127.0.0.1:18080/ui/) | Consultas, etapas y tareas distribuidas. |
| Spark | [Structured Streaming](http://127.0.0.1:14040/StreamingQuery/) | Consulta activa y microlotes del lector continuo. |

1. En Superset inicia sesión con `academico` y su contraseña de aplicación. Abre el tablero en vivo y conserva la pestaña abierta.
2. En MinIO inicia sesión con su cuenta de aplicación. En **Object Browser** abre el bucket `bronze` y la carpeta `academico`. Después recorre `gold/academico` para mostrar carpetas de tablas, datos y metadatos.
3. En HDFS abre **Datanodes** y luego el explorador. Relaciona `.11`, `.12` y `.13` con VM1, VM2 y VM3.
4. En YARN abre **Nodes** y **Applications**. Durante el ETL muestra su progreso y al terminar el estado de la aplicación.
5. En Trino, si pide usuario, utiliza `academico`. Abre una consulta para mostrar sus etapas y tareas.
6. En Spark abre **Structured Streaming**. El lector continuo debe estar ejecutándose para que esta interfaz responda.

Las contraseñas de aplicación están configuradas en el archivo privado `/home/kevin/bigdata-academico/infra/.env`, variables `SUPERSET_PASSWORD`, `MINIO_ROOT_USER` y `MINIO_ROOT_PASSWORD`. Utiliza las claves entregadas al administrador y conserva ese archivo fuera de las capturas y de la entrega.

Los cuatro dashboards históricos también siguen disponibles:

| Dashboard | Enlace | Contenido |
| --- | --- | --- |
| Matrícula | [Abrir](http://127.0.0.1:18090/superset/dashboard/academico-matricula/) | Inscripciones y distribución académica. |
| Rendimiento | [Abrir](http://127.0.0.1:18090/superset/dashboard/academico-rendimiento/) | Notas y aprobación. |
| Asistencia | [Abrir](http://127.0.0.1:18090/superset/dashboard/academico-asistencia/) | Asistencias y ausentismo. |
| Retención | [Abrir](http://127.0.0.1:18090/superset/dashboard/academico-retencion/) | Continuidad entre periodos. |

Cada tablero histórico tiene dos KPI y tres gráficos y consulta Gold del ETL por archivos. El quinto tablero tiene cuatro KPI y tres gráficos y consulta `iceberg.gold.actividad_minuto`.

### 3.2. Nueve interfaces individuales

| VM | DataNode: almacenamiento | NodeManager: recursos YARN | Trino: rol |
| --- | --- | --- | --- |
| VM1 | [19864/datanode.html](http://127.0.0.1:19864/datanode.html) | [18042/node](http://127.0.0.1:18042/node) | [18080/v1/info](http://127.0.0.1:18080/v1/info) |
| VM2 | [29864/datanode.html](http://127.0.0.1:29864/datanode.html) | [28042/node](http://127.0.0.1:28042/node) | [28080/v1/info](http://127.0.0.1:28080/v1/info) |
| VM3 | [39864/datanode.html](http://127.0.0.1:39864/datanode.html) | [38042/node](http://127.0.0.1:38042/node) | [38080/v1/info](http://127.0.0.1:38080/v1/info) |

Abre una fila por máquina. DataNode muestra su estado y almacenamiento local, NodeManager muestra salud y recursos, y `/v1/info` devuelve JSON de Trino. Espera `coordinator: true` en VM1 y `false` en VM2/VM3, con estado `ACTIVE`.

Utiliza estos enlaces para abrir cada nodo desde Windows, incluso cuando una página central tenga enlaces hacia nombres o direcciones privadas.

**Para explicar la captura.** Las interfaces individuales identifican el almacenamiento, los recursos y el rol SQL de cada VM. Los puertos locales del túnel permiten distinguir servicios que usan el mismo puerto dentro de cada nodo.

## 4. Ubuntu: identificar los servicios de cada VM

En las tres sesiones Ubuntu ejecuta el mismo bloque.

```bash
cd ~/bigdata-academico
if docker ps -q >/dev/null 2>&1; then
  d() { docker "$@"; }
else
  d() { sudo docker "$@"; }
fi
hostname
pwd -P
ip -br -4 addr show lo
systemctl is-active bigdata-interfaces bigdata-tunel
d ps --filter label=com.docker.compose.project=bigdata-academico \
  --format 'table {{.Names}}\t{{.Status}}'
```

Con todo iniciado, VM1 muestra `ubuntuserver`, IP `.11` y doce servicios: los diez principales más `generador` y `streaming`. VM2 muestra `vm2`, IP `.12` y cuatro servicios. VM3 muestra `vm3`, IP `.13` y cuatro servicios. Define la función `d` otra vez si abres una nueva sesión SSH.

Después ejecuta el siguiente bloque en cada nodo.

```bash
case "$(hostname -s)" in
  ubuntuserver) nodo=vm1 ;;
  vm2) nodo=vm2 ;;
  vm3) nodo=vm3 ;;
esac
. "infra/nodos/$nodo.env"
printf 'Nodo %s | IP %s | broker %s\n' "$nodo" "$NODE_IP" "$NODE_ID"
curl -fsS "http://$NODE_IP:8080/v1/info" | python3 -m json.tool
d exec bigdata-academico-datanode-1 ls /project-data/datanode/current
d exec bigdata-academico-kafka-1 sh -c \
  'ls -d /var/lib/kafka/data/academico.eventos-*'
d exec bigdata-academico-kafka-1 printenv KAFKA_NODE_ID KAFKA_PROCESS_ROLES
```

La IP privada aparece en `lo` por el diseño de red del proyecto. Es normal que esa interfaz muestre `UNKNOWN`. Completa la comprobación con los servicios y registros del clúster.

Para registrar el consumo de recursos ejecuta también `d stats --no-stream` en cada VM.

**Para explicar la captura.** Se identifica cada máquina por hostname e IP, se comprueban sus servicios y se inspecciona su almacenamiento local. Trino muestra `coordinator: true` en VM1 y `false` en los workers. Los brokers se identifican como 1, 2 y 3.

## 5. VM1: comprobar HDFS, YARN y Kafka

```bash
hdfs_ac() {
  d exec -e HADOOP_HOME=/opt/hadoop \
    -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf \
    bigdata-academico-namenode-1 /opt/hadoop/bin/hdfs "$@"
}
yarn_ac() {
  d exec -e HADOOP_HOME=/opt/hadoop \
    -e HADOOP_CONF_DIR=/tmp/academico-hadoop-conf \
    bigdata-academico-resourcemanager-1 /opt/hadoop/bin/yarn "$@"
}
hdfs_ac dfsadmin -report | grep -E 'Live datanodes|^Name:|^Hostname:'
hdfs_ac dfs -ls /academico/defensa/bronze
hdfs_ac dfs -cat /academico/verificacion/lectura.txt
hdfs_ac fsck /academico/verificacion/lectura.txt -files -blocks -locations
yarn_ac node -list -states RUNNING
yarn_ac application -list -appStates FINISHED
```

**Resultado esperado.** Tres DataNodes, seis archivos de entrada, archivo de prueba de 40 bytes HEALTHY con tres copias en `.11`, `.12` y `.13` y tres NodeManagers RUNNING.

Si la lista de aplicaciones terminadas está vacía tras un reinicio del ResourceManager, esa salida por sí sola no demuestra un ETL terminado. Muestra un registro anterior con su fecha o ejecuta el paso 7 para obtener una evidencia actual.

**Para explicar la captura.** HDFS confirma la lectura del archivo y una copia en cada VM sin bloques perdidos ni corruptos. YARN registra tres nodos disponibles.

```bash
brokers=10.77.36.11:9092,10.77.36.12:9092,10.77.36.13:9092
d exec bigdata-academico-kafka-1 \
  /opt/kafka/bin/kafka-metadata-quorum.sh \
  --bootstrap-server "$brokers" describe --status
d exec bigdata-academico-kafka-1 \
  /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server "$brokers" --describe --topic academico.eventos
```

**Resultado esperado.** Tres votantes KRaft, tres particiones, réplica 3 y los ID `1,2,3` en el ISR de cada partición.

**Para explicar la captura Kafka.** El quorum KRaft administra los metadatos. El topic académico tiene tres particiones con tres réplicas sincronizadas por partición. Los líderes y el orden de los brokers pueden cambiar.

## 6. VM1: mostrar y ejecutar el generador Faker

Los códigos se muestran con `less academico/generar.py` y `less academico/verificar.py`. Pulsa `q` para salir. La prueba siguiente crea otro conjunto reproducible en una carpeta nueva. El ETL del paso 7 usa las fuentes originales de `datos/bronze` que ya están en HDFS.

```bash
cd ~/bigdata-academico
salida="demo-faker-$(date +%Y%m%d-%H%M%S)"
d run --rm --user "$(id -u):$(id -g)" --entrypoint python \
  -v "$PWD/academico:/app:ro" -v "$PWD/datos:/datos" \
  bigdata-academico/generador:1.0 \
  /app/generar.py --destino "/datos/$salida"
d run --rm --user "$(id -u):$(id -g)" --entrypoint python \
  -v "$PWD/academico:/app:ro" -v "$PWD/datos:/datos" \
  bigdata-academico/generador:1.0 \
  /app/verificar.py "/datos/$salida"
ls -lh "datos/$salida"
cat "datos/$salida/manifiesto.json"
```

**Para explicar la captura.** Faker genera 720 estudiantes, 48 materias, cuatro periodos, 7.384 inscripciones y 199.368 eventos. El validador comprueba las claves, el orden temporal, la unicidad y el cálculo de las notas. La imagen `bigdata-academico/generador:1.0` ya contiene Faker y queda creada con la instalación del flujo continuo. Esta prueba conserva `datos/bronze` y utiliza otra carpeta para su salida.

## 7. VM1: ejecutar el ETL distribuido y VM2 mostrar SQL

El ETL vuelve a publicar las cinco tablas Silver y cinco Gold desde la fuente validada. Puedes ejecutarlo antes de la demostración continua para reducir la carga simultánea. Espera a que termine antes de comprobar las salidas. Para una exposición breve también puedes mostrar los registros previos, identificando su fecha.

```bash
cd ~/bigdata-academico
mkdir -p auditoria
set -o pipefail
registro="auditoria/etl-defensa-$(date -u +%Y%m%dT%H%M%SZ).log"
SPARK_YARN_JARS_LOCAL=/project-data/spark-3.5.8/jars \
  bash infra/ejecutar-spark-vm1.sh lotes-yarn 2>&1 | tee "$registro"
yarn_ac application -list -appStates FINISHED
```

La variante usa las 252 bibliotecas Spark ya verificadas en los NodeManagers de VM1 y VM2. Busca el ID nuevo de aplicación, el resultado SUCCEEDED y diez líneas PUBLICADA en el registro. Puede tardar varios minutos.

En VM2, mientras el ETL trabaja, puedes abrir el NodeManager en la interfaz web o comprobar recursos y contenedores desde otra sesión de la misma VM.

```bash
d stats --no-stream
```

Una vez finalizado el ETL, ejecuta las diez consultas desde la sesión de VM2.

```bash
cd ~/bigdata-academico
python3 academico/trino_consultar.py \
  --sql 'SELECT node_id, coordinator, state FROM system.runtime.nodes ORDER BY node_id'
python3 academico/trino_consultar.py --archivo academico/consultas.sql
python3 academico/trino_consultar.py \
  --sql 'SELECT node_id, count(*) AS tareas FROM system.runtime.tasks GROUP BY node_id ORDER BY node_id'
```

**Para explicar la captura.** El cliente SQL de VM2 consulta al coordinador de VM1. Trino registra a los dos workers y distribuye las tareas según cada ejecución. La ejecución del archivo analítico debe indicar `Consultas ejecutadas: 10`. La consulta posterior de tareas es una comprobación independiente y sus conteos varían según el instante.

## 8. VM1: iniciar y observar el generador permanente

El generador produce aproximadamente **dos eventos nuevos por segundo**. Usa inscripciones existentes del último periodo y crea asistencias y calificaciones con hora UTC actual. Cada veinte eventos añade una repetición deliberada para comprobar la deduplicación.

### 8.1. Comprobar e iniciar

```bash
cd /home/kevin/bigdata-academico
bash infra/en-vivo.sh estado
```

Si ambos servicios ya están ejecutándose, continúa con los registros. Para iniciarlos o reanudarlos:

```bash
bash infra/en-vivo.sh iniciar
bash infra/en-vivo.sh estado
```

El comando administra `generador` y `streaming` mediante el Compose de VM1 y el complemento `infra/compose.en-vivo.yml`. Permanecen activos al cerrar SSH. La política `unless-stopped` permite a Docker recuperarlos tras arrancar la VM si estaban habilitados. Spark conserva el avance en `estado/streaming`.

### 8.2. Mostrar las confirmaciones del productor

```bash
d logs -f --tail 5 bigdata-academico-generador
```

Observa la sesión `LIVE-…`, `eventos_generados`, `mensajes_confirmados` y `mensajes_pendientes`. Los informes aparecen aproximadamente cada diez segundos. Las confirmaciones de Kafka pueden llegar después de generar los mensajes.

Pulsa `Ctrl+C` para salir de la vista del registro. El servicio sigue publicando.

### 8.3. Mostrar los microlotes

```bash
d logs --since 10m bigdata-academico-streaming 2>&1 \
  | grep -E 'STREAMING_ACTIVO|MICROLOTE'
```

Para observar los siguientes microlotes de forma permanente:

```bash
d logs -f --tail 40 bigdata-academico-streaming 2>&1 \
  | grep --line-buffered -E 'STREAMING_ACTIVO|MICROLOTE'
```

El disparador es de 30 segundos y la duración real depende del procesamiento. `MICROLOTE` se imprime después de escribir las capas. Pulsa `Ctrl+C` para volver a la consola. Mantén Spark abierto en el navegador.

**Para explicar la captura.** El productor Python envía eventos académicos permanentemente a Kafka. Structured Streaming los procesa en microlotes y conserva un checkpoint para continuar desde el avance registrado.

## 9. VM2 y VM3: observar eventos nuevos continuamente

Estos comandos se quedan escuchando hasta pulsar `Ctrl+C`. Abre otra pestaña SSH si necesitas ejecutar consultas mientras mantienes visible el consumidor. Define la función `d` del paso 4 en cada sesión nueva.

### 9.1. En Ubuntu de VM2

```bash
cd /home/logan/bigdata-academico
d exec bigdata-academico-kafka-1 \
  /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server 10.77.36.12:9092 \
  --topic academico.eventos \
  --group "vivo-vm2-$(date +%s)" \
  --property print.partition=true --property print.key=true
```

El grupo nuevo espera los mensajes publicados desde su registro. Observa las claves `LIVE-…` y el JSON con inscripción, estudiante, materia, periodo y fecha.

### 9.2. En Ubuntu de VM3

```bash
cd /home/ubuntu/bigdata-academico
d exec bigdata-academico-kafka-1 \
  /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server 10.77.36.13:9092 \
  --topic academico.eventos \
  --partition 2 --offset latest \
  --property print.partition=true --property print.key=true
```

Este observador sigue solo la partición 2 desde su final actual. Puede mostrar menos mensajes que VM2, que observa las tres particiones. Para limitar una captura puedes añadir `--max-messages 10 --timeout-ms 60000`.

La consola demuestra la lectura desde clientes de estas VM. El ISR del paso 5 acredita las réplicas sincronizadas entre brokers. Los observadores no modifican el checkpoint de Spark.

**Captura VM2.** VM2 observa eventos académicos nuevos mediante Kafka. Las claves y marcas de tiempo permiten relacionarlos con el productor de VM1.

**Captura VM3.** VM3 observa mensajes nuevos de la partición 2. Su broker también participa en las réplicas sincronizadas verificadas en el clúster.

## 10. VM2: consultar Gold del flujo continuo

En otra terminal SSH de VM2:

```bash
cd /home/logan/bigdata-academico
python3 academico/trino_consultar.py --sql \
  "SELECT inicio,tipo,sede,carrera_id,eventos,ausencias,notas_validas
   FROM iceberg.gold.actividad_minuto
   ORDER BY inicio DESC,tipo,sede,carrera_id LIMIT 8"
```

Repite después de otro microlote para comparar resultados recientes. La tabla agrega por minuto, tipo de evento, sede y carrera. El cliente envía SQL al coordinador de VM1 y Trino planifica el trabajo con sus workers.

**Para explicar la captura.** Desde VM2 se consultan los agregados recientes de Gold a través de Trino, comprobando que los resultados de streaming están disponibles para la analítica y los dashboards.

## 11. VM1: seguir una sesión por Bronze, Silver y Gold

| Capa | Tabla Trino | Función |
| --- | --- | --- |
| Bronze | `iceberg.bronze.eventos_kafka` | JSON original, topic, partición y offset. Conserva repeticiones de negocio enviadas como mensajes distintos. |
| Silver | `iceberg.silver.eventos_stream` | Validación y un registro por `evento_id`. |
| Gold por hora | `iceberg.gold.indicadores_ventana` | Eventos, ausencias y media de notas por hora y tipo. |
| Gold por minuto | `iceberg.gold.actividad_minuto` | JOIN con estudiantes y agregación por minuto, tipo, sede y carrera. Fuente del nuevo dashboard. |

En VM1 recupera la sesión más reciente desde los informes del generador:

```bash
cd ~/bigdata-academico
sql_ac() { python3 academico/trino_consultar.py --sql "$1"; }
sesion=$(d logs --tail 200 bigdata-academico-generador 2>/dev/null |
  python3 -c 'import json,sys
sesion = ""
for linea in sys.stdin:
    try:
        sesion = json.loads(linea).get("sesion", sesion)
    except json.JSONDecodeError:
        pass
print(sesion)')
printf 'Sesión actual: %s\n' "$sesion"
```

Continúa cuando `sesion` tenga un valor `LIVE-…`. Si está vacío, espera al primer informe y repite el bloque.

```bash
if [ -n "$sesion" ]; then
  sql_ac "SELECT count(*) AS mensajes_bronze
    FROM iceberg.bronze.eventos_kafka
    WHERE json_extract_scalar(json,'$.evento_id') LIKE '$sesion-%'"
  sql_ac "SELECT tipo,count(*) AS eventos_unicos
    FROM iceberg.silver.eventos_stream
    WHERE evento_id LIKE '$sesion-%' GROUP BY tipo ORDER BY tipo"
fi
sql_ac "SELECT inicio,tipo,sum(eventos) AS eventos,sum(ausencias) AS ausencias
  FROM iceberg.gold.actividad_minuto
  WHERE inicio >= CAST(current_timestamp AT TIME ZONE 'UTC' AS timestamp) - INTERVAL '15' MINUTE
  GROUP BY inicio,tipo ORDER BY inicio DESC,tipo LIMIT 8"
```

Bronze puede tener más mensajes que Silver por los duplicados deliberados. Las consultas sucesivas también pueden observar microlotes diferentes mientras sigue el procesamiento. Gold reúne todas las sesiones y productores de cada ventana, por lo que su total no identifica una sola sesión.

**Para explicar la captura.** Se sigue el prefijo de una sesión desde los mensajes crudos de Bronze hasta los eventos únicos de Silver. Gold resume los datos procesados en ventanas temporales consultadas por Superset.

## 12. Windows: demostrar la actualización de Superset

1. Mantén activos generador, lector Spark y túnel SSH.
2. Abre [Actividad académica en vivo](http://127.0.0.1:18090/superset/dashboard/academico-en-vivo/).
3. Muestra sus cuatro KPI: eventos recientes, ausentismo, nota media y aprobación.
4. Muestra sus tres gráficos: eventos por minuto, ausentismo por sede y nota media por carrera.
5. Deja el tablero abierto y toma otra captura después de uno o dos refrescos. La actualización automática está configurada cada 30 segundos.
6. Relaciona los cambios con los JSON `LIVE-…`, el microlote terminado y Gold reciente.

El dataset selecciona las ventanas de `actividad_minuto` cuyo inicio cae en los últimos quince minutos, usando UTC. Al avanzar el tiempo salen ventanas antiguas y entran nuevas. El KPI de eventos puede estabilizarse o disminuir. Los registros completos permanecen en Bronze y Silver.

El cambio aparece después de terminar el microlote y llegar el refresco del dashboard. Los cuatro dashboards históricos muestran el conjunto del ETL por archivos.

Si necesitas volver a publicar la configuración del tablero, espera datos recientes en Gold y ejecuta en VM1:

```bash
bash infra/en-vivo.sh tablero
```

**Para explicar la captura.** Superset consulta Gold mediante Trino y actualiza automáticamente cuatro KPI y tres gráficos para seguir asistencia y calificaciones recientes por sede y carrera.

La prueba del 1 de diciembre observó `972 → 1.029 → 1.087` eventos durante tres muestras con la página abierta. Son valores de esa prueba, los de tu defensa cambiarán. [Resultados](evidencias/38-actualizacion-superset.json) · [Captura](evidencias/capturas/38-superset-en-vivo-3.png)

## 13. VM1: ejecutar el consumidor Python

El productor por archivos y el consumidor Python están en `academico/kafka_eventos.py`. Puedes mostrarlos con `less academico/kafka_eventos.py` y salir con `q`. El generador y productor permanente están en `academico/generar_continuo.py`.

Demuestra también el consumidor Python del proyecto. Lee el historial del topic y valida al menos 199.368 IDs únicos.

```bash
d run --rm --network host \
  bigdata-academico/kafka-cliente:2.12.2 \
  --servidores 10.77.36.11:9092 \
  verificar --grupo "defensa-python-$(date +%s)" --minimo 199368
```

Puede tardar mientras recupera el historial. Busca la confirmación de eventos únicos leídos. El verificador tiene un límite de seis minutos y depende de que Kafka conserve ese historial. La recepción continua del proyecto la realiza Spark. El anexo incluye una prueba adicional de un lote identificable.

## 14. VM1: mostrar el catálogo, las tablas y sus archivos

```bash
cd ~/bigdata-academico
sql_ac() { python3 academico/trino_consultar.py --sql "$1"; }
curl -fsS -o /dev/null -w 'MinIO HTTP %{http_code}\n' http://127.0.0.1:9000/minio/health/ready
curl -fsS -o /dev/null -w 'Superset HTTP %{http_code}\n' http://127.0.0.1:8090/health
d exec bigdata-academico-postgres-1 \
  psql -U hive -d metastore_compat -Atc 'SELECT count(*) FROM "TBLS"'
ss -lnt | grep ':9083'
sql_ac "SELECT array_agg(table_name ORDER BY table_name) FROM iceberg.information_schema.tables WHERE table_schema='gold'"
sql_ac 'SHOW CREATE TABLE iceberg.gold.actividad_minuto'
sql_ac 'SELECT file_format,file_path,record_count FROM iceberg.gold."actividad_minuto$files" LIMIT 5'
```

Muestra los siete nombres Gold, cinco del ETL y dos de streaming, el formato Parquet, la compresión Snappy y la dirección del objeto en MinIO. Abre también [MinIO](http://127.0.0.1:19001/) para enseñar los originales de `bronze/academico` y los objetos de `gold/academico`.

**Para explicar la captura.** MinIO y Superset responden HTTP 200. PostgreSQL conserva el catálogo y Hive escucha en el puerto 9083. Las consultas muestran las tablas Iceberg y sus archivos Parquet almacenados en MinIO.

## 15. Ubicaciones físicas y archivos que debes mostrar

Las rutas relativas parten de la carpeta del proyecto de la VM indicada en el paso 1.

| Elemento | VM | Ruta |
| --- | --- | --- |
| Generador inicial y validador | VM1 | `academico/generar.py` y `academico/verificar.py` |
| Generador y productor permanente | VM1 | `academico/generar_continuo.py` |
| Productor por archivo y consumidor Python | VM1 | `academico/kafka_eventos.py` |
| Lote de prueba identificable | VM1 | `academico/eventos_defensa.py` |
| Aplicaciones Spark | VM1 | `academico/spark_lotes.py` y `academico/spark_streaming.py` |
| Lanzador YARN | VM1 | `infra/ejecutar-spark-vm1.sh` |
| Arranque del lector y operación continua | VM1 | `infra/spark/iniciar-streaming.sh` y `infra/en-vivo.sh` |
| Compose de cada máquina | Cada VM | `infra/compose.vm1.yml`, `infra/compose.vm2.yml` o `infra/compose.vm3.yml` según el nodo |
| Complemento continuo e imagen Python | VM1 | `infra/compose.en-vivo.yml` y `infra/generador.Dockerfile` |
| Configuración pública del nodo | Cada VM | `infra/nodos/vm1.env`, `infra/nodos/vm2.env` o `infra/nodos/vm3.env` |
| Cliente y consultas SQL | VM1 y VM2 | `academico/trino_consultar.py` y `academico/consultas.sql` |
| Configuración de dashboards | VM1 | `academico/dashboards.py` y `academico/dashboard_en_vivo.py` |
| Fuentes originales | VM1 | `datos/bronze` |
| Checkpoint | VM1 | `estado/streaming`, montado como `/checkpoint` en el lector |
| Entrada HDFS | Clúster | `/academico/defensa/bronze`, consultada con `hdfs_ac` |
| Bloques locales | Cada DataNode | `/project-data/datanode` dentro de su contenedor |
| Particiones Kafka | Cada broker | `/var/lib/kafka/data` dentro de su contenedor |
| Fuentes en MinIO | VM1 | `s3://bronze/academico/`, visibles en Object Browser |
| Iceberg | VM1 | Buckets `bronze`, `silver` y `gold` bajo `academico` |
| Guía actual y copia de entrega | VM1 | `GUIA_DEMOSTRACION_COMPLETA.md` y `entrega/GUIA_DEMOSTRACION_COMPLETA.md` |
| Evidencias documentales | Windows y copia de entrega VM1 | `evidencias` y `entrega/evidencias`, respectivamente |

Para mostrar la ubicación física de los volúmenes en el Ubuntu de cada VM:

```bash
d inspect bigdata-academico-datanode-1 bigdata-academico-kafka-1 \
  --format '{{.Name}}{{println}}{{range .Mounts}}{{println .Type .Source "->" .Destination}}{{end}}'
```

En VM1 muestra también los montajes de MinIO, PostgreSQL, Superset y el lector:

```bash
d inspect bigdata-academico-minio-1 bigdata-academico-postgres-1 \
  bigdata-academico-superset-1 bigdata-academico-streaming \
  --format '{{.Name}}{{println}}{{range .Mounts}}{{println .Type .Source "->" .Destination}}{{end}}'
```

Estos comandos indican el volumen o directorio del host que respalda cada ruta interna. HDFS y MinIO tienen sus propios espacios de rutas y se recorren con sus clientes o interfaces.

Para mostrar la documentación desde Ubuntu de VM1:

```bash
cd /home/kevin/bigdata-academico/entrega
ls
ls evidencias
less GUIA_DEMOSTRACION_COMPLETA.md
```

Pulsa `q` para salir y regresa a la carpeta de ejecución:

```bash
cd /home/kevin/bigdata-academico
```

## 16. VM1: detener, reanudar y cambiar la frecuencia

Para detener únicamente el generador y permitir que Spark termine lo pendiente:

```bash
cd ~/bigdata-academico
bash infra/en-vivo.sh detener
```

Para reanudar el productor y asegurar que el lector está iniciado:

```bash
bash infra/en-vivo.sh iniciar
```

Para configurar un evento nuevo por segundo:

```bash
EVENTO_INTERVALO=1 bash infra/en-vivo.sh iniciar
```

Para volver al intervalo de medio segundo:

```bash
EVENTO_INTERVALO=0.5 bash infra/en-vivo.sh iniciar
```

Un cambio de configuración puede recrear el productor, que empezará otra sesión `LIVE-…`. El checkpoint permanece. `Ctrl+C` en `logs -f` termina esa vista y en el consumidor de consola termina ese observador. Para parar el productor utiliza `detener`.

## 17. Orden y capturas de la defensa

| Orden | Dónde | Captura y resultado que debes mostrar |
| --- | --- | --- |
| 1 | Las tres terminales Ubuntu | Identidad, IP, carpeta, servicios y recursos del paso 4. |
| 2 | Interfaces individuales | DataNode, NodeManager y rol Trino de cada VM. |
| 3 | VM1 y navegador | HDFS HEALTHY con tres copias y tres nodos YARN RUNNING. |
| 4 | VM1 | Quorum Kafka y tres réplicas sincronizadas por partición. |
| 5 | VM1 y YARN | Faker validado y ETL SUCCEEDED. Indica si usas un registro anterior. |
| 6 | VM2 y Trino | Diez consultas y nodos SQL activos. |
| 7 | Windows | Cuatro dashboards históricos con KPI y gráficos. |
| 8 | VM1 y Spark | Confirmaciones crecientes del productor y microlotes terminados. |
| 9 | VM2 y VM3 | JSON nuevos con prefijo LIVE y marcas de tiempo. |
| 10 | VM1 o VM2 | Bronze, Silver y Gold reciente. |
| 11 | Windows | Dos capturas del dashboard en vivo en refrescos distintos. |
| 12 | VM1 y MinIO | Archivos Parquet, metadatos Iceberg y objetos originales. |

Copia el texto breve del paso correspondiente debajo de cada captura y anota VM, hora y resultado observado. Los conteos actuales cambian durante la generación permanente.

## 18. Solución de incidencias durante la demostración

| Síntoma | Qué comprobar |
| --- | --- |
| `python3: can't open file …/academico/trino_consultar.py` | Ejecuta `cd ~/bigdata-academico` en esa VM y repite. |
| `d: command not found` | Define la función del paso 4 en esa sesión SSH. |
| El túnel indica puerto ocupado | Revisa si ya está abierto y usa esa ventana. El túnel completo necesita todos sus puertos locales disponibles. |
| La interfaz deja de cargar | Comprueba VPN, VM1, la terminal del túnel y el servicio de destino. |
| Falta generador o streaming | En VM1 consulta `bash infra/en-vivo.sh estado` y, si corresponde, ejecuta `iniciar`. |
| Tablero en vivo sin datos | Comprueba productor, microlotes y Gold. Espera eventos recientes procesados y el siguiente refresco. |
| El KPI deja de subir permanentemente | Es una ventana móvil de quince minutos. Salen de la vista las ventanas antiguas. |
| El consumidor no muestra mensajes | Confirma que el generador esté activo. Espera el registro del grupo de VM2 y nuevos mensajes de la partición 2 en VM3. |
| Kafka muestra ISR incompleto | Revisa el broker y la conectividad de la VM ausente antes de declarar la prueba correcta. |
| YARN no lista aplicaciones terminadas | Muestra un registro previo identificado por fecha o vuelve a ejecutar el ETL. |
| VM3 está RUNNING pero no ejecuta ese ETL | Compara sus 256 MiB YARN con los 1.024 MiB necesarios por ejecutor. Muestra también HDFS, Kafka y Trino en VM3. |
| Conteos distintos entre etapas | Compara la misma sesión después de un microlote. Considera duplicados, pendientes y alcance de las ventanas Gold. |

## Anexo. Prueba controlada de diez mensajes

El flujo continuo es la demostración principal. Este ensayo adicional permite comprobar un lote con resultado conocido aunque el generador permanente siga activo. Ejecuta en VM1 con la función `d` disponible:

```bash
cd ~/bigdata-academico
mkdir -p auditoria
demo=$(mktemp -d "$PWD/auditoria/demo.XXXXXX")
python3 academico/eventos_defensa.py \
  datos/bronze/inscripciones.csv "$demo/eventos.jsonl" | tee "$demo/resumen.json"
lote=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['lote'])" "$demo/resumen.json")
printf 'Lote de prueba: %s\n' "$lote"
d run --rm --network host -v "$demo:/entrada:ro" \
  bigdata-academico/kafka-cliente:2.12.2 \
  --servidores 10.77.36.11:9092,10.77.36.12:9092,10.77.36.13:9092 \
  publicar /entrada/eventos.jsonl
```

Después de terminar el microlote, consulta en la misma terminal:

```bash
python3 academico/trino_consultar.py --sql \
  "SELECT count(*) AS mensajes FROM iceberg.bronze.eventos_kafka
   WHERE json_extract_scalar(json,'$.evento_id') LIKE '$lote-%'"
python3 academico/trino_consultar.py --sql \
  "SELECT tipo,count(*) AS eventos_unicos,
     sum(CASE WHEN estado_asistencia='ausente' THEN 1 ELSE 0 END) AS ausencias,
     avg(calificacion) AS promedio_nota
   FROM iceberg.silver.eventos_stream
   WHERE evento_id LIKE '$lote-%' GROUP BY tipo ORDER BY tipo"
```

Espera diez confirmaciones, diez mensajes Bronze y ocho eventos únicos Silver: cuatro asistencias con una ausencia y cuatro calificaciones con media 77,5. Gold incorpora esos ocho eventos a las ventanas correspondientes junto con los demás productores.

Consulta también la [guía del flujo continuo](GUIA_STREAMING_CONTINUO.md), la [instalación paso a paso](GUIA_INSTALACION_PASO_A_PASO.md) y los [requisitos académicos](GUIA_BIGDATA.md).
