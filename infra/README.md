# Manual de despliegue del sistema académico

El [manual completo de instalación y despliegue](../GUIA_INSTALACION_PASO_A_PASO.md) organiza la instalación inicial, los requisitos, la validación y la recuperación por VM. El [mapa del repositorio](../docs/ESTRUCTURA_DEL_REPOSITORIO.md) localiza sus archivos.

Para operar el productor permanente y el lector Spark de VM1, usa `bash infra/en-vivo.sh iniciar` desde el proyecto. El [manual del flujo continuo](../GUIA_STREAMING_CONTINUO.md) incluye el tablero de Superset, la parada del productor y las pruebas desde VM2 y VM3. Este modo usa el complemento `compose.en-vivo.yml` y el checkpoint persistente del lector.

Ejecuta cada etapa desde la carpeta `~/bigdata-academico` de la VM correspondiente. Consulta la [memoria del proyecto](../AGENTS.md) para el acceso SSH y el [registro de evidencias](../evidencias/README.md) para el estado confirmado.

## Red y componentes

Los enlaces SSH privados son punto a punto. Cada VM tiene su dirección de proyecto y una ruta específica a cada par. Las cuentas de túnel usan claves dedicadas y tienen las sesiones interactivas deshabilitadas. Las conexiones SSH de administración mantienen sus puertos originales.

| Servicio | VM | Puertos TCP |
| --- | --- | --- |
| HDFS NameNode | VM1 | 8020 RPC, 9870 web |
| HDFS DataNode | VM1, VM2 y VM3 | 9866 bloques, 9867 IPC, 9864 web |
| YARN ResourceManager | VM1 | 8030 a 8033 RPC y 8088 web |
| YARN NodeManager | VM1, VM2 y VM3 | 8040 localización, 8041 gestión, 8042 web |
| Kafka KRaft | VM1, VM2 y VM3 | 9092 broker, 9093 controlador |
| PostgreSQL del metastore | VM1 | 5432 en Docker, 55432 en localhost |
| MinIO | VM1 | 9000 API en red privada y localhost, 9001 consola en localhost |
| Hive Metastore | VM1 | 9083 Thrift |
| Trino | VM1, VM2 y VM3 | 8080 HTTP en la red privada |
| Superset | VM1 | 8090 en localhost, 8088 en Docker |

### Topología de las máquinas virtuales

~~~mermaid
flowchart TB
    WIN["Navegador en Windows"]
    subgraph V1["VM1 · 10.77.36.11"]
        M1["HDFS NameNode · YARN ResourceManager"]
        W1["HDFS DataNode · YARN NodeManager · Kafka broker 1"]
        L1["MinIO · Hive Metastore · PostgreSQL"]
        A1["Trino Coordinator · Superset"]
    end
    subgraph V2["VM2 · 10.77.36.12"]
        W2["HDFS DataNode · YARN NodeManager"]
        K2["Kafka broker 2 · Trino Worker"]
    end
    subgraph V3["VM3 · 10.77.36.13"]
        W3["HDFS DataNode · YARN NodeManager"]
        K3["Kafka broker 3 · Trino Worker"]
    end
    WIN -->|"Reenvío SSH a VM1"| A1
    M1 <--> W1
    M1 <-->|"Túnel privado VM1 a VM2"| W2
    M1 <-->|"Túnel privado VM1 a VM3"| W3
    W1 <-->|"Kafka"| K2
    W1 <-->|"Kafka"| K3
    K2 <-->|"Túnel privado VM2 a VM3"| K3
    A1 <-->|"Distribución de consultas"| K2
    A1 <-->|"Distribución de consultas"| K3
    A1 --> L1
~~~

### Flujo de archivos y eventos

```mermaid
flowchart LR
    A[Archivos Faker] --> B[MinIO Bronze]
    A --> K[Kafka KRaft en tres VM]
    K --> S[Spark Structured Streaming]
    A --> H[HDFS y YARN en tres VM]
    H --> E[Spark ETL en YARN]
    S --> I[Tablas Iceberg en MinIO]
    E --> I
    I --> T[Trino]
    M[Hive Metastore y PostgreSQL] --> T
    T --> U[Superset]
```

## Arranque por etapas

1. En el arranque inicial ejecuta `bash infra/preparar-vm.sh` con la cuenta SSH de cada VM. Este paso crea la carpeta, detiene los contenedores Docker que estaban activos y registra sus puertos y recursos en `auditoria`. Una vez preparadas las tres VM, ejecuta `bash infra/instalar-docker.sh` donde haga falta Docker. Comprueba la red privada antes de arrancar los servicios que la utilicen.
2. En VM1 ejecuta `bash infra/arrancar-vm1.sh` para PostgreSQL y MinIO. La primera ejecución genera sus claves en `infra/.env` con permisos privados. Carga los datos con este comando desde la carpeta del proyecto.

   ~~~bash
   bash infra/cargar-bronze.sh "$PWD/datos/bronze"
   ~~~
3. Ejecuta `bash infra/desplegar-nodo.sh vmN validar` y `bash infra/desplegar-nodo.sh vmN descargar` para cada nodo. Usa `sudo` en VM3 para acceder a Docker. Inicia la fase `coordinacion` en VM1 y confirma 8020 y 8031 antes de iniciar la fase `trabajadores` en las tres VM. En VM1 ejecuta `bash infra/verificar-cluster.sh hadoop`.
4. Inicia la fase `kafka` en cada VM. En VM1 ejecuta `bash infra/verificar-cluster.sh kafka` para comprobar el quorum, los tres brokers y el topic `academico.eventos`.
5. Inicia Hive Metastore con `docker compose --env-file infra/.env --env-file infra/nodos/vm1.env -f infra/compose.vm1.yml up -d --build hive-metastore`. El Compose usa PostgreSQL para el catálogo y S3A para las ubicaciones de MinIO. Prepara los archivos de Trino con `bash infra/trino/preparar.sh vmN` en cada VM y aporta las credenciales MinIO como variables de esa instancia antes de arrancar Trino.
6. Usa `python academico/kafka_eventos.py --servidores 10.77.36.11:9092 publicar datos/bronze/eventos.jsonl` para publicar el flujo. Usa la acción `verificar` con un grupo de consumo único y `--minimo 199368` para comprobar esta primera generación.
7. Ejecuta `bash infra/ejecutar-spark-vm1.sh yarn` para probar la conexión al clúster y `bash infra/ejecutar-spark-vm1.sh lotes-yarn` para transformar los seis archivos Bronze de HDFS. Después de la carga inicial, ejecuta `bash infra/en-vivo.sh iniciar` en VM1 para administrar un generador permanente y un único lector con el checkpoint existente. El anexo de la guía completa conserva la prueba de un lote identificable. Guarda el ID de YARN, el número del microlote y los conteos de Bronze, Silver y Gold.
8. Ejecuta las [consultas analíticas](../academico/consultas.sql) con `python academico/trino_consultar.py --archivo academico/consultas.sql`. Inicia Superset con `bash infra/arrancar-superset.sh`. Con las tablas Gold disponibles y la contraseña de Superset cargada como variable de entorno, ejecuta `python3 academico/dashboards.py` para publicar y comprobar los cuatro dashboards. Cada tablero histórico incluye el propósito, la fuente Gold, dos KPI, una serie por periodo y dos comparaciones. Con eventos recientes procesados, ejecuta `bash infra/en-vivo.sh tablero` para publicar el quinto dashboard, con cuatro KPI, tres gráficos y refresco automático.

Si se reintenta la inicialización, conserva los volúmenes de NameNode, DataNodes, Kafka, MinIO y PostgreSQL. Los scripts verifican puertos, registros y datos antes de dar por concluida cada etapa.

El modo `lotes-yarn` distribuye Java 11 con la aplicación para que los ejecutores puedan escribir en Iceberg. La primera ejecución verifica el SHA-256 del archivo oficial antes de cargarlo en HDFS. Para validar un ETL, comprueba el estado de YARN, las diez líneas `PUBLICADA` del registro de Spark y las tablas resultantes en Trino.

En este clúster, VM1 y VM2 tienen los 252 JAR de Spark 3.5.8 verificados en el volumen de sus NodeManagers. Para reutilizarlos durante la defensa, ejecuta `SPARK_YARN_JARS_LOCAL=/project-data/spark-3.5.8/jars bash infra/ejecutar-spark-vm1.sh lotes-yarn`. El comando del paso 7 distribuye las bibliotecas de Spark a través de HDFS cuando no se selecciona esa ruta.

## Abrir las interfaces desde Windows

En PowerShell abre el túnel completo siguiente y conserva la sesión mientras uses el navegador. Si ya está abierto, utiliza esa ventana.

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

| Interfaz | Enlace |
| --- | --- |
| Superset | [18090](http://127.0.0.1:18090/) |
| MinIO | [19001](http://127.0.0.1:19001/) |
| HDFS | [19870](http://127.0.0.1:19870/dfshealth.html) |
| YARN | [18088](http://127.0.0.1:18088/cluster/nodes) |
| Trino | [18080](http://127.0.0.1:18080/ui/) |
| Spark continuo | [14040](http://127.0.0.1:14040/StreamingQuery/) |
| Dashboard en vivo | [Actividad académica en vivo](http://127.0.0.1:18090/superset/dashboard/academico-en-vivo/) |

La [guía completa](../GUIA_DEMOSTRACION_COMPLETA.md#3-windows-entrar-a-las-interfaces-paso-a-paso) detalla los cinco tableros y las nueve interfaces individuales de los nodos. Las contraseñas se conservan en el archivo privado de VM1. Spark expone su interfaz mientras su lector está activo.
