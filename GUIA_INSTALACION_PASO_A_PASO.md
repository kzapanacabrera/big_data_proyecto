# Manual de instalación y despliegue del sistema académico Big Data

Actualizado el **1 de diciembre de 2026**. Reconstruye la instalación inicial e incorpora el generador permanente, el lector administrado por Compose y el quinto dashboard. Los comandos permiten reproducirlo sobre **tres VM limpias** con el mismo inventario. Para presentar el sistema ya instalado, abre la [guía completa de demostración](GUIA_DEMOSTRACION_COMPLETA.md). Los pasos iniciales de preparación detienen contenedores y el ETL vuelve a publicar tablas.

**Orden de trabajo.** Primero se prepararon los tres hosts, Docker y la red. Después se levantaron almacenamiento y catálogo, Hadoop, Kafka y Trino según sus dependencias. Los datos alimentaron dos procesos independientes, el ETL por archivos en YARN y el streaming por Kafka. Superset necesitó que las tablas Gold y Trino ya estuvieran disponibles. Los números de cada evidencia identifican la ejecución histórica, que incluyó pruebas intermedias y reintentos.

| VM | Acceso desde Windows | Carpeta de trabajo | Servicios que recibe |
| --- | --- | --- | --- |
| VM1 | `ssh -p 2222 kevin@26.198.56.191` | `/home/kevin/bigdata-academico` | Coordinación HDFS/YARN, trabajador Hadoop, broker 1, MinIO, PostgreSQL, Hive, coordinador Trino y Superset. Aquí se lanzan los clientes Spark y se ejecutan generador y lector continuos. |
| VM2 | `ssh -p 2222 logan@26.114.70.108` | `/home/logan/bigdata-academico` | DataNode, NodeManager, broker 2, worker Trino y cliente para demostrar SQL |
| VM3 | `ssh -p 4444 ubuntu@26.32.88.239` | `/home/ubuntu/bigdata-academico` | DataNode, NodeManager, broker 3 y worker Trino |

**Ir a una etapa** · [Docker y puertos](#2-preparar-los-hosts-reservar-los-puertos-e-instalar-docker) · [Red privada](#3-construir-la-red-privada-entre-las-tres-máquinas) · [Faker y Bronze](#4-generar-los-datos-y-cargar-bronze-en-minio) · [Hadoop](#5-levantar-hdfs-y-yarn-en-orden) · [Kafka](#6-formar-el-quorum-kafka-y-publicar-desde-python) · [Hive y Trino](#7-conectar-postgresql-hive-metastore-minio-y-trino) · [Spark en YARN](#8-validar-spark-sobre-yarn) · [ETL](#9-ejecutar-el-etl-académico-distribuido-y-publicar-iceberg) · [Streaming](#10-procesar-kafka-con-spark-structured-streaming) · [SQL y Superset](#11-ejecutar-sql-y-construir-los-tableros-de-superset) · [Reinicio](#12-qué-se-corrigió-y-cómo-comprobar-un-reinicio)

## 0. Requisitos y forma de usar el manual

Este manual sirve para una instalación inicial y para documentar cómo se construyó el proyecto. El sistema existente se opera con la [guía de demostración completa](GUIA_DEMOSTRACION_COMPLETA.md) y la [guía del flujo permanente](GUIA_STREAMING_CONTINUO.md).

| Requisito | Comprobación |
| --- | --- |
| Windows | VPN conectada, PowerShell, clientes `ssh` y `scp`, `tar` y Python. Git permite gestionar el repositorio local. |
| Ubuntu por VM | Cuenta SSH con acceso administrativo, disco disponible y comunicación con los otros nodos. |
| Descargas iniciales | Acceso a los registros de imágenes, PyPI, Maven y la descarga Java utilizada por el lanzador. |
| Recursos del entorno documentado | VM1: 4 CPU y 13.209 MiB RAM. VM2: 3 CPU y 2.968 MiB. VM3: 4 CPU y 3.398 MiB. Son mediciones del entorno, no una garantía para otras cargas. |
| Espacio YARN en VM1 | La configuración exige al menos 3.072 MiB libres en sus directorios locales. Revisa el espacio antes de construir imágenes y ejecutar el ETL. |
| Nombre del proyecto Compose | `bigdata-academico` en las tres VM. |
| Claves privadas | Se crean o transfieren en Ubuntu y permanecen fuera de la entrega pública. |

**Windows:**

```powershell
Get-Command ssh, scp, tar, python, git
```

**Ubuntu, en las tres VM antes de configurar la red:**

```bash
sudo apt-get update
sudo apt-get install -y python3 curl openssl openssh-client openssh-server iproute2 iputils-ping tar
sudo systemctl enable --now ssh
hostname
nproc
free -m
df -h
```

En el inventario documentado los hostnames son `ubuntuserver`, `vm2` y `vm3`. Si reconstruyes las VM con otros nombres, asigna la variable `nodo` manualmente al ID correcto. Los archivos `infra/nodos/*.env` contienen las IP y recursos públicos del clúster.

**Regla de avance:** termina la comprobación de cada etapa antes de iniciar la siguiente. Guarda sus resultados en `auditoria/` del nodo y traslada a `evidencias/` las salidas y capturas seleccionadas, identificando fecha, VM y aplicación. Los comandos de preparación inicial detienen contenedores, por eso se utilizan al construir el entorno.


## 1. Crear las carpetas y distribuir el código

**Windows, PowerShell.** Conecta la VPN y abre `C:\Users\KEVIN ZAPANA\Desktop\big_data_proy`. Para una instalación inicial, este bloque empaqueta sólo archivos fuente de infraestructura, crea la carpeta de trabajo y los copia a cada host. VM1 recibe además las aplicaciones. VM2 recibe los dos archivos que necesita para la demostración SQL. El archivo temporal utiliza un nombre único. El bucle interrumpe la distribución si una copia falla.

```powershell
Set-Location -LiteralPath 'C:\Users\KEVIN ZAPANA\Desktop\big_data_proy'
$nodos = @(
  @{ id='vm1'; login='kevin@26.198.56.191'; puerto=2222 },
  @{ id='vm2'; login='logan@26.114.70.108'; puerto=2222 },
  @{ id='vm3'; login='ubuntu@26.32.88.239'; puerto=4444 }
)
$paquete = Join-Path $env:TEMP ("bigdata-infra-" + [guid]::NewGuid() + ".tgz")
$fuentes = @('.dockerignore','infra/.dockerignore','infra/servicios-comunes.yml',
  'infra/compose.vm1.yml','infra/compose.vm2.yml','infra/compose.vm3.yml',
  'infra/compose.en-vivo.yml','infra/spark/iniciar-streaming.sh',
  'infra/nodos','infra/hadoop/iniciar.sh','infra/trino/preparar.sh',
  'infra/hive/core-site.xml','infra/superset/iniciar.sh')
$fuentes += @(Get-ChildItem infra -File | Where-Object { $_.Extension -in '.sh','.Dockerfile' } | ForEach-Object { 'infra/' + $_.Name })
tar -czf $paquete @fuentes
if ($LASTEXITCODE) { throw 'Falló la creación del paquete.' }
foreach ($n in $nodos) {
  $destino = $n.login
  $puerto = $n.puerto
  ssh -p $puerto $destino 'mkdir -p ~/bigdata-academico/auditoria'
  if ($LASTEXITCODE) { throw "Carpeta pendiente en $destino" }
  scp -P $puerto $paquete "${destino}:bigdata-academico/auditoria/infra-inicial.tgz"
  if ($LASTEXITCODE) { throw "Copia pendiente en $destino" }
  ssh -p $puerto $destino 'cd ~/bigdata-academico && tar -xzf auditoria/infra-inicial.tgz'
  if ($LASTEXITCODE) { throw "Extracción pendiente en $destino" }
}
scp -P 2222 -r academico kevin@26.198.56.191:bigdata-academico/
if ($LASTEXITCODE) { throw 'Falló la copia de las aplicaciones a VM1.' }
ssh -p 2222 logan@26.114.70.108 'mkdir -p ~/bigdata-academico/academico'
if ($LASTEXITCODE) { throw 'Falló la creación de la carpeta SQL en VM2.' }
scp -P 2222 academico/trino_consultar.py academico/consultas.sql logan@26.114.70.108:bigdata-academico/academico/
if ($LASTEXITCODE) { throw 'Falló la copia del cliente SQL a VM2.' }
```

En cada terminal Ubuntu, identifica el nodo por su hostname y conserva la sesión para los pasos siguientes. Si el host nuevo todavía tiene otro nombre, asigna `nodo=vm1`, `nodo=vm2` o `nodo=vm3` según la tabla. Antes de continuar confirma `pwd` y el contenido del archivo de ese nodo.

```bash
cd ~/bigdata-academico
case "$(hostname -s)" in
  ubuntuserver) nodo=vm1 ;;
  vm2) nodo=vm2 ;;
  vm3) nodo=vm3 ;;
  *) echo "Asigna nodo=vm1, vm2 o vm3 según la máquina antes de continuar." ;;
esac
pwd -P
hostname
cat "infra/nodos/$nodo.env"
```

## 2. Preparar los hosts, reservar los puertos e instalar Docker

**En las tres VM, sólo para la preparación inicial.** `preparar-vm.sh` crea `auditoria/preparacion-*.log`, registra los contenedores activos, los detiene, comprueba que quedaron cero, y guarda sockets, memoria y disco. Conserva imágenes, volúmenes y contenedores detenidos. En el despliegue original había cero activos en cada host. Docker ya existía en VM1 y VM2. Se instaló en VM3. [Preparación y versiones](evidencias/01-docker-resumen.txt) · [Puertos antes del despliegue](evidencias/04-red-y-puertos.txt)

```bash
cd ~/bigdata-academico
bash infra/preparar-vm.sh
bash infra/instalar-docker.sh
if docker ps -q >/dev/null 2>&1; then d() { docker "$@"; }; else d() { sudo docker "$@"; }; fi
d version --format '{{.Server.Version}}'
d compose version
d run --rm hello-world
ss -lntu
df -h "$PWD"
free -m
```

El instalador usa los paquetes Ubuntu `docker.io` y `docker-compose-v2` donde faltan. El entorno registrado ejecutó **Docker Engine 29.1.3 y Compose 2.40.3**. Las versiones disponibles al reconstruir dependen del repositorio de Ubuntu. `d` se usará como acceso local a Docker. Los scripts de despliegue que llaman directamente a Docker requieren el mismo permiso. En las instalaciones observadas, VM1 y VM2 podían invocarlo con su usuario y VM3 necesitaba `sudo`. En una VM1 o VM2 limpia, si tu usuario aún no tiene acceso a Docker, ejecuta el bloque siguiente y vuelve a conectar por SSH antes de continuar. VM3 también puede usar la función `d` y `desplegar` con `sudo`.

```bash
sudo usermod -aG docker "$USER"
```

Tras reconectar, vuelve a definir `nodo` y los auxiliares. Define este auxiliar en cada terminal.

```bash
desplegar() {
  if docker ps -q >/dev/null 2>&1; then
    bash infra/desplegar-nodo.sh "$nodo" "$1"
  else
    sudo bash infra/desplegar-nodo.sh "$nodo" "$1"
  fi
}
```

| Nodo y dirección | Puertos que necesita el proyecto | Clientes o función |
| --- | --- | --- |
| Las tres IP privadas | 9864/9866/9867 (DataNode), 8040/8041/8042 (NodeManager), 9092/9093 (Kafka), 8080 (Trino) | Bloques HDFS, gestión YARN, clientes y quorum Kafka, coordinador y workers SQL |
| VM1 privada, 10.77.36.11 | 8020/9870 (NameNode), 8030–8033/8088 (ResourceManager), 9000 (API MinIO), 9083 (Hive) | Clientes Hadoop, Spark y Trino |
| VM1, localhost | 55432 → 5432 PostgreSQL, 9000 API y 9001 consola MinIO, 8090 → 8088 Superset | Catálogo, administración del lago y visualización |
| VM1 mientras corre Spark | 4040 como primer puerto de UI disponible | Consulta de progreso desde el navegador. Comprueba el puerto utilizado si hay dos aplicaciones simultáneas. |
| SSH | 2222 en los anfitriones de VM1 y VM2, 4444 en el de VM3 | El operador entra por la dirección VPN correspondiente. En Ubuntu el servidor SSH atiende en 22. |

Comprueba en `ss` la **dirección y el puerto**. Un mismo número en hosts distintos es normal. Si un servicio preexistente ocupa una dirección necesaria, identifícalo y resuelve esa colisión antes de iniciar los contenedores. [Mapa observado después del arranque](evidencias/23-servicios-y-puertos.txt)

## 3. Construir la red privada entre las tres máquinas

Las direcciones VPN dan acceso administrativo. Los servicios anuncian IP privadas estables, `10.77.36.11`, `.12` y `.13`. La red del proyecto se implementó con enlaces SSH punto a punto y rutas específicas. Las claves de **túnel** y de **host** tienen funciones diferentes. Cada nodo recibe la clave pública de túnel del anterior y la clave pública de host del siguiente. [Configuración implementada](infra/red-cluster.sh) · [Prueba de conectividad](evidencias/05-red-privada.txt)

**En cada VM**, prepara la cuenta `bigdata-tunnel` y recoge las dos claves públicas. La identidad privada que genera el script se queda en esa VM.

```bash
cd ~/bigdata-academico
mkdir -p auditoria/red
sudo bash infra/red-cluster.sh preparar "$nodo" > auditoria/red/publicas.txt
sed -n 's/^TunnelKey: //p' auditoria/red/publicas.txt > auditoria/red/tunel.pub
sed -n 's/^HostKey: //p' auditoria/red/publicas.txt > auditoria/red/host.pub
ssh-keygen -lf auditoria/red/tunel.pub
ssh-keygen -lf auditoria/red/host.pub
```

| Receptor | `incoming.pub` | `next-host.pub` | Enlace saliente |
| --- | --- | --- | --- |
| VM1 | Túnel público de VM3 | Host público de VM2 | VM1 → VM2 por `tun41` |
| VM2 | Túnel público de VM1 | Host público de VM3 | VM2 → VM3 por `tun42` |
| VM3 | Túnel público de VM2 | Host público de VM1 | VM3 → VM1 por `tun43` |

**En el PowerShell del paso 1**, intercambia únicamente esos archivos públicos. La carpeta temporal deja disponible la copia pública empleada para comprobar las huellas.

```powershell
$claves = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("bigdata-publicas-" + [guid]::NewGuid()))
foreach ($n in $nodos) {
  foreach ($tipo in 'tunel','host') {
    $archivo = Join-Path $claves.FullName "$($n.id)-$tipo.pub"
    scp -P $n.puerto "$($n.login):bigdata-academico/auditoria/red/$tipo.pub" $archivo
    if ($LASTEXITCODE) { throw "Falló la lectura de $tipo en $($n.id)" }
  }
}
for ($i = 0; $i -lt $nodos.Count; $i++) {
  $actual = $nodos[$i]
  $anterior = $nodos[($i + 2) % 3]
  $siguiente = $nodos[($i + 1) % 3]
  scp -P $actual.puerto (Join-Path $claves.FullName "$($anterior.id)-tunel.pub") "$($actual.login):bigdata-academico/auditoria/red/incoming.pub"
  if ($LASTEXITCODE) { throw "Falló incoming.pub de $($actual.id)" }
  scp -P $actual.puerto (Join-Path $claves.FullName "$($siguiente.id)-host.pub") "$($actual.login):bigdata-academico/auditoria/red/next-host.pub"
  if ($LASTEXITCODE) { throw "Falló next-host.pub de $($actual.id)" }
}
```

**En las tres VM** ejecuta primero `configurar`. Cuando las tres hayan completado esa fase, inicia en cada una `bigdata-tunel.service`. El script instala `/etc/bigdata-academico/red-cluster.sh`, configura SSH para la cuenta de túnel y crea las unidades `bigdata-interfaces.service` y `bigdata-tunel.service`. Confirma las rutas y espera respuestas de los otros dos nodos antes de usar Docker para el clúster.

```bash
sudo bash infra/red-cluster.sh configurar "$nodo" "$PWD/auditoria/red"
```

```bash
sudo systemctl start bigdata-tunel.service
systemctl is-active bigdata-interfaces.service bigdata-tunel.service
. "infra/nodos/$nodo.env"
ip -br -4 addr show lo
for par in 10.77.36.11 10.77.36.12 10.77.36.13; do
  if [ "$par" != "$NODE_IP" ]; then
    ip route get "$par"
    ping -c 2 -W 3 -I "$NODE_IP" "$par"
  fi
done
```

## 4. Generar los datos y cargar Bronze en MinIO

**En Windows** se generaron los archivos con Faker 40.63.0, semilla `20261128` y 720 estudiantes. Para **reproducir la generación**, usa un directorio de salida nuevo y vacío. Conserva los archivos originales en `datos\bronze` para reproducir exactamente la carga registrada. El validador comprueba claves foráneas, unicidad y cronología de los eventos, asistencia y cálculo de notas. [Generador](academico/generar.py) · [Validación](evidencias/03-datos-faker.txt)

```powershell
Set-Location -LiteralPath 'C:\Users\KEVIN ZAPANA\Desktop\big_data_proy'
$entorno = Join-Path $env:TEMP ("bigdata-faker-" + [guid]::NewGuid())
python -m venv $entorno
$py = Join-Path $entorno 'Scripts\python.exe'
& $py -m pip install -r academico/requirements.txt
if ($LASTEXITCODE) { throw 'Faker no se instaló.' }
$nueva = Join-Path $env:TEMP ("bigdata-bronze-" + [guid]::NewGuid())
& $py academico/generar.py --destino $nueva --estudiantes 720 --semilla 20261128
if ($LASTEXITCODE) { throw 'Falló la generación.' }
& $py academico/verificar.py $nueva
if ($LASTEXITCODE) { throw 'Falló la validación.' }
```

**Transferencia a una VM1 limpia.** Usa `tar` y `scp` para preservar los bytes de las fuentes originales. En VM1 comprueba el contenido tras extraerlo. El directorio `datos/bronze` ya existente en la instalación de defensa contiene la carga validada.

```powershell
$bronze = Join-Path $env:TEMP ("bronze-faker-" + [guid]::NewGuid() + ".tgz")
tar -czf $bronze datos/bronze
if ($LASTEXITCODE) { throw 'Falló el empaquetado Bronze.' }
scp -P 2222 $bronze kevin@26.198.56.191:bigdata-academico/auditoria/bronze-faker.tgz
if ($LASTEXITCODE) { throw 'Falló la copia de Bronze.' }
ssh -p 2222 kevin@26.198.56.191 'cd ~/bigdata-academico && test ! -e datos/bronze && tar -xzf auditoria/bronze-faker.tgz'
```

**En VM1**, inicia PostgreSQL 16 y MinIO. `arrancar-vm1.sh` genera `infra/.env` con permisos privados, comprueba puertos, construye la imagen MinIO desde el binario con SHA-256 fijado y valida la base y la API. `cargar-bronze.sh` crea los buckets `bronze`, `silver` y `gold`, carga las fuentes y vuelve a leer cada objeto para comparar sus bytes. Para objetos ya existentes exige que el hash coincida. [Datos verificados en VM1](evidencias/09-datos-faker-vm1.txt) · [Siete rutas y hashes](evidencias/12-bronze-minio.txt)

```bash
cd ~/bigdata-academico
set -o pipefail
python3 academico/verificar.py datos/bronze
bash infra/arrancar-vm1.sh
bash infra/cargar-bronze.sh "$PWD/datos/bronze" | tee auditoria/bronze-minio.log
```

**Salida de referencia.** 48 materias, cuatro semestres, 7.384 inscripciones y notas finales, 177.216 eventos de asistencia y 22.152 eventos de calificación. El conjunto suma 199.368 eventos únicos. En MinIO las siete fuentes aparecen bajo `bronze/academico`.

## 5. Levantar HDFS y YARN en orden

**En las tres VM**, con `nodo` y `desplegar` de los pasos 1 y 2, valida el Compose y descarga las imágenes Hadoop 3.4.2 y Kafka 4.1.1. La validación comprueba IP privada y puertos libres antes del primer arranque. En un despliegue activo, para validar sólo la sintaxis usa `docker compose … config --quiet` con los archivos del nodo, como en el paso 7.

```bash
desplegar validar
desplegar descargar
```

**Sólo en VM1**, inicia el NameNode y el ResourceManager. Comprueba que aparezcan los listeners 8020 y 8031. Después, **en las tres VM** inicia los trabajadores. El script Hadoop prepara su configuración y formatea el volumen de nombres en el primer arranque si está vacío. Las unidades persistentes conservan nombres, bloques y registros entre reinicios.

```bash
# Sólo VM1
desplegar coordinacion
ss -lnt | grep -E ':(8020|8031)\b'
```

```bash
# VM1, VM2 y VM3, después de que responda la coordinación
desplegar trabajadores
```

```bash
# VM1, cuando hayan arrancado los tres trabajadores
bash infra/verificar-cluster.sh hadoop
```

La verificación debe mostrar `Live datanodes (3)`, tres NodeManagers `RUNNING` y el texto que se escribió y se leyó en `/academico/verificacion/lectura.txt`. El clúster configura réplica HDFS 3 por defecto. Los recursos YARN configurados son 4.096 MiB/3 vcores en VM1, 1.024 MiB/2 en VM2 y 256 MiB/1 en VM3. VM1 reserva al menos 3.072 MiB de disco libre para que su NodeManager se mantenga sano. [Configuración por nodo](infra/nodos) · [Prueba HDFS y YARN](evidencias/10-hadoop.txt)

## 6. Formar el quorum Kafka y publicar desde Python

**En cada VM** inicia `kafka`. Cada broker participa también como controlador KRaft. Los IDs 1/2/3 usan 9092 para clientes y 9093 para el quorum. Cuando estén en marcha los tres, el verificador de VM1 comprueba el quorum y los brokers, crea el topic `academico.eventos` si falta y muestra sus particiones y réplicas.

```bash
# VM1, VM2 y VM3
desplegar kafka
```

```bash
# VM1
bash infra/verificar-cluster.sh kafka
```

**Primera carga, sólo en VM1.** Construye el cliente desde la raíz porque el Dockerfile copia `academico/kafka_eventos.py` y sus requisitos. El productor publica cada línea JSON usando `evento_id` como clave y cuenta confirmaciones. El consumidor lee desde el inicio y valida que la clave sea el ID del mensaje. Es una publicación de todo el historial. Para una nueva defensa usa el generador permanente o el lote identificable de la guía completa, conservando el historial existente.

```bash
cd ~/bigdata-academico
set -o pipefail
d build -f infra/kafka-cliente.Dockerfile -t bigdata-academico/kafka-cliente:2.12.2 .
brokers=10.77.36.11:9092,10.77.36.12:9092,10.77.36.13:9092
d run --rm --network host -v "$PWD/datos/bronze:/entrada:ro" bigdata-academico/kafka-cliente:2.12.2 \
  --servidores "$brokers" publicar /entrada/eventos.jsonl | tee auditoria/kafka-publicacion.log
d run --rm --network host bigdata-academico/kafka-cliente:2.12.2 \
  --servidores "$brokers" verificar --grupo "verificacion-$(date -u +%s)" --minimo 199368 | tee auditoria/kafka-consumo.log
```

La salida debe mostrar tres particiones con réplica 3 e ISR con los tres brokers, 199.368 confirmaciones y 199.368 claves únicas leídas. El historial real contiene un reintento de publicación que explica el mayor número bruto del primer microlote. [Quorum y topic](evidencias/11-kafka.txt) · [Producción y consumo](evidencias/15-publicacion-kafka.txt)

## 7. Conectar PostgreSQL, Hive Metastore, MinIO y Trino

**VM1.** El catálogo operativo usa Hive Metastore 4.0.0, controlador JDBC PostgreSQL 42.7.7 y `metastore_compat`. La primera configuración del proyecto usó Hive 4.0.1. Se conservó su base anterior al adoptar la versión compatible con Spark. En una instalación limpia el Compose actual ya crea `metastore_compat`. El archivo `infra/hive/core-site.xml` configura S3A contra MinIO y lee los secretos del entorno.

```bash
cd ~/bigdata-academico
d compose --env-file infra/.env --env-file infra/nodos/vm1.env -f infra/compose.vm1.yml up -d --build hive-metastore
ss -lnt | grep ':9083'
d exec bigdata-academico-postgres-1 psql -U hive -d metastore_compat -c '\dt'
```

Espera la inicialización del esquema antes de arrancar los clientes. La prueba histórica encontró 83 tablas internas del catálogo y el servicio Thrift accesible en `10.77.36.11:9083`. [Prueba del catálogo](evidencias/13-hive-metastore.txt)

**En VM2 y VM3, sólo al preparar una instalación limpia**, transfiere por el SSH de la red privada las dos variables que Trino necesita para leer MinIO. VM1 conserva `infra/.env`. Cada worker conserva sólo `infra/.env.trino`. El bloque usa un temporal privado, comprueba ambas variables sin imprimirlas y sólo instala el archivo si terminó la copia. Usa la cuenta SSH de VM1 cuando aparezca el aviso interactivo.

```bash
(
  set -eu
  umask 077
  temporal=$(mktemp "$PWD/infra/.env.trino.XXXXXX")
  trap 'rm -f -- "$temporal"' EXIT
  ssh -p 22 kevin@10.77.36.11 'cd ~/bigdata-academico && grep -E "^MINIO_ROOT_(USER|PASSWORD)=" infra/.env' > "$temporal"
  grep -q '^MINIO_ROOT_USER=.' "$temporal"
  grep -q '^MINIO_ROOT_PASSWORD=.' "$temporal"
  install -m 600 "$temporal" infra/.env.trino
)
```

**En las tres VM**, genera localmente la configuración del rol y del catálogo Iceberg para Trino 484. Ejecuta el siguiente bloque primero en VM1 y después en VM2 y VM3. El coordinador usa `coordinator=true` y `node-scheduler.include-coordinator=false`. Los workers descubren al coordinador por `10.77.36.11:8080`.

```bash
bash infra/trino/preparar.sh "$nodo"
if [ "$nodo" = vm1 ]; then entorno=infra/.env; else entorno=infra/.env.trino; fi
d compose --env-file "$entorno" --env-file "infra/nodos/$nodo.env" -f "infra/compose.$nodo.yml" config --quiet
d compose --env-file "$entorno" --env-file "infra/nodos/$nodo.env" -f "infra/compose.$nodo.yml" up -d trino
```

```bash
# VM1 o VM2, cuando hayan arrancado los tres servicios Trino
python3 academico/trino_consultar.py --sql 'SELECT node_id, coordinator, state FROM system.runtime.nodes ORDER BY 1'
python3 academico/trino_consultar.py --sql 'SHOW SCHEMAS FROM iceberg'
```

Deben aparecer `academico-vm1`, `academico-vm2` y `academico-vm3` activos y el catálogo debe poder consultarse. Los esquemas académicos se crean durante Spark. [Configuración Trino](infra/trino/preparar.sh) · [Prueba de los roles](evidencias/17-trino.txt)

## 8. Validar Spark sobre YARN

**VM1.** Se usó la imagen `apache/spark:3.5.8`. El lanzador copia la configuración activa de Hadoop desde el NameNode y arranca un cliente `spark-submit` que solicita recursos a YARN. La prueba Spark Pi verifica el envío antes de transformar datos académicos. Reserva esta etapa para un momento con recursos en las tres VM.

```bash
cd ~/bigdata-academico
set -o pipefail
bash infra/ejecutar-spark-vm1.sh yarn 2>&1 | tee auditoria/spark-pi-instalacion.log
```

Anota el ID nuevo y el resultado. En la prueba documentada `application_1795907958005_0001` terminó `SUCCEEDED`, con `Pi is roughly 3.139273924092405`, ApplicationMaster en VM2 y ejecutor en VM1. [Resultado de Spark Pi](evidencias/14-spark-yarn.txt)

## 9. Ejecutar el ETL académico distribuido y publicar Iceberg

**VM1.** El lanzador `lotes-yarn` sube una copia de los seis archivos originales a HDFS si faltan. Prepara Java 11 Temurin validado por SHA-256 para los ejecutores y el ApplicationMaster. El cliente Spark usa Iceberg 1.9.2, Hive Metastore y el endpoint S3 de MinIO. El primer arranque requiere acceso desde el entorno de instalación para descargar imágenes, Java y dependencias Maven.

```bash
cd ~/bigdata-academico
set -o pipefail
bash infra/ejecutar-spark-vm1.sh lotes-yarn 2>&1 | tee auditoria/etl-academico-instalacion.log
grep 'PUBLICADA ' auditoria/etl-academico-instalacion.log
python3 academico/trino_consultar.py --sql "SELECT (SELECT count(*) FROM iceberg.silver.estudiantes) AS estudiantes, (SELECT count(*) FROM iceberg.silver.inscripciones) AS inscripciones, (SELECT count(*) FROM iceberg.silver.eventos) AS eventos"
python3 academico/trino_consultar.py --sql 'SHOW TABLES FROM iceberg.gold'
```

**Cómo se obtuvo la ejecución de defensa.** Se verificaron 252 JAR de Spark en los NodeManagers de VM1 y VM2. En esos nodos ya preparados se usó `SPARK_YARN_JARS_LOCAL=/project-data/spark-3.5.8/jars bash infra/ejecutar-spark-vm1.sh lotes-yarn`. Para un entorno limpio, el bloque anterior deja que Spark distribuya las bibliotecas por HDFS. El modo `lotes` también se probó como ensayo local. El resultado que demuestra ejecución distribuida corresponde a `lotes-yarn`.

**Transformaciones.** Spark aplica esquemas de tipos, valida claves y fechas, deduplica por ID, filtra notas y estados de asistencia, y usa uniones por estudiante, materia, periodo e inscripción. Las uniones izquierdas conservan inscripciones aunque una medida falte. Escribe cinco tablas Silver y cinco Gold en Iceberg con Parquet y Snappy. El riesgo usa nota y asistencia. La retención compara periodos consecutivos con observación posterior. [Lógica completa](academico/spark_lotes.py) · [Fuentes, reglas y granularidad](academico/README.md)

**Criterio de salida.** Diez líneas `PUBLICADA`, aplicación YARN `FINISHED / SUCCEEDED` y Silver con `720 / 7384 / 199368`. La ejecución conservada duró 7 min 14 s. Los registros identifican 81 tareas en VM1 y 11 en VM2. [Entrada, resultado y ejecutores](evidencias/25-etl-academico-yarn.txt)

## 10. Procesar Kafka con Spark Structured Streaming

**VM1.** Este proceso se ejecuta en `local[2]` dentro de un contenedor independiente en VM1. Lee el Kafka distribuido, valida los eventos por microlotes y publica tablas Iceberg. El ETL del paso 9 es la aplicación académica distribuida sobre YARN. Ambas aplicaciones comparten catálogo y almacenamiento.

**Primera carga en una instalación limpia.** La opción predeterminada procesa todo lo disponible y termina. El checkpoint del host queda en `estado/streaming`.

```bash
cd ~/bigdata-academico
set -o pipefail
bash infra/ejecutar-spark-vm1.sh streaming 2>&1 | tee auditoria/streaming-inicial.log
python3 academico/trino_consultar.py --sql "SELECT (SELECT count(*) FROM iceberg.bronze.eventos_kafka) AS mensajes, (SELECT count(*) FROM iceberg.silver.eventos_stream) AS unicos, (SELECT count(*) FROM iceberg.gold.indicadores_ventana) AS filas_ventana"
```

Bronze usa topic, partición y offset para identificar el mensaje recibido. Silver valida JSON y deduplica por `evento_id` dentro del microlote y frente a los eventos ya guardados. Gold recalcula indicadores por hora y tipo. La versión actual también publica agregados por minuto, sede y carrera en `actividad_minuto`. La carga histórica leyó 341.487 mensajes con reintentos y produjo 199.368 eventos únicos y 108 filas en Gold. Una publicación inicial sin reintentos puede tener un conteo bruto menor. [Procesamiento implementado](academico/spark_streaming.py) · [Resultados de la prueba](evidencias/20-streaming-y-sql.txt)

**Modo permanente actual.** Después de terminar la primera carga, inicia un único lector y el productor Python mediante el complemento Compose de VM1. Conserva el mismo checkpoint. Este modo reemplaza el arranque manual con `nohup` que se utilizó en pruebas anteriores.

```bash
cd ~/bigdata-academico
d volume inspect bigdata-academico_ivy >/dev/null
d compose --env-file infra/.env --env-file infra/nodos/vm1.env \
  -f infra/compose.vm1.yml -f infra/compose.en-vivo.yml config --quiet
bash infra/en-vivo.sh iniciar
bash infra/en-vivo.sh estado
d logs --tail 5 bigdata-academico-generador
d logs --tail 100 bigdata-academico-streaming 2>&1 \
  | grep -E 'STREAMING_ACTIVO|MICROLOTE'
```

El volumen Ivy queda creado por los lanzamientos Spark anteriores. El productor y lector tienen política `unless-stopped`. El generador reutiliza inscripciones existentes, envía aproximadamente dos eventos nuevos por segundo y añade un duplicado cada veinte eventos. Los IDs comienzan con `LIVE-` y cambian de sesión al reiniciar el productor.

Además del agregado por hora, el código actual publica `iceberg.gold.actividad_minuto`. Une los eventos de Silver con estudiantes para calcular métricas por minuto, sede y carrera. Guarda datos Parquet/Snappy y metadatos Iceberg en MinIO.

**Criterio de salida:** ambos servicios en ejecución, informes del productor con confirmaciones y microlotes terminados. El tablero del paso 13 se publica cuando Gold tenga datos recientes. Las comprobaciones en VM2 y VM3 están en la [guía completa](GUIA_DEMOSTRACION_COMPLETA.md#9-vm2-y-vm3-observar-eventos-nuevos-continuamente).


## 11. Ejecutar SQL y construir los tableros de Superset

**VM2.** Ejecuta las diez consultas una vez que existan las tablas Gold. La versión actual reúne cinco del ETL y dos de streaming. El cliente usa HTTP hacia el coordinador desde `academico/trino_consultar.py` y presenta hasta cinco filas de muestra por consulta.

```bash
cd ~/bigdata-academico
set -o pipefail
python3 academico/trino_consultar.py --archivo academico/consultas.sql | tee auditoria/consultas-defensa.log
```

**VM1.** Construye Superset 5.0.0 con el cliente Trino 0.336.0. El script genera localmente las variables privadas, migra los metadatos, crea la cuenta `academico` si falta e inicia el servidor. El provisionador registra la conexión `Trino académico`, sus datasets Gold, los gráficos y las distribuciones de los cuatro dashboards. Lee la contraseña del entorno de un subshell y comprueba los datos mediante la API.

```bash
cd ~/bigdata-academico
bash infra/arrancar-superset.sh
(
  set -e
  . infra/.env
  export SUPERSET_PASSWORD
  python3 academico/dashboards.py
)
curl -fsS http://127.0.0.1:8090/health
```

**Comprobación visual.** En Windows abre el túnel y los cuatro tableros de la [guía de defensa](GUIA_DEFENSA_POR_VM.md#6-presentar-las-decisiones-en-superset). Deben aparecer propósito, tabla Gold, dos KPI, una tendencia y dos comparaciones en cada tablero. El origen de datos es `trino://academico@10.77.36.11:8080/iceberg/gold`. En la defensa de prueba se abrieron las cuatro pestañas antes de publicar los diez mensajes y se consultó la ventana en vivo con Trino. [Tableros](evidencias/31-superset-tableros.txt) · [Ventana verificada](evidencias/32-streaming-defensa-final.txt)

## 12. Qué se corrigió y cómo comprobar un reinicio

| Situación observada | Solución aplicada o comprobación que corresponde |
| --- | --- |
| Cuatro contenedores Hadoop anteriores volvieron a ocupar puertos de VM1 | Se identificaron por sus nombres sin prefijo de proyecto, se detuvieron y se cambió su política a `unless-stopped`. Antes de cualquier actuación revisa `docker ps -a`, `ss -lnt` y los nombres. [Recuperación documentada](evidencias/28-recuperacion-vm1.txt) |
| NodeManager de VM1 marcado como no saludable | Se revisó el espacio disponible y se ajustó la configuración de VM1 a utilización máxima de 95 % y mínimo libre de 3.072 MiB. Comprueba `df -h` y el estado del nodo en YARN. |
| Bloqueos durante la construcción de imágenes en VM1 | La imagen de MinIO usa el binario oficial fijado por versión y SHA-256. Las etapas pesadas se ejecutaron en secuencia. [Implementación MinIO](infra/minio.Dockerfile) |
| Compatibilidad del catálogo y de Java | Hive 4.0.0 y `metastore_compat` sirven el catálogo actual. El ETL de YARN distribuye Java 11 para poder ejecutar Iceberg. [Lanzador Spark](infra/ejecutar-spark-vm1.sh) |
| Reinicios de VM3 | El registro del invitado mostró bloqueos de CPU. Después se verificaron 4 CPU lógicas y 3.398 MiB de RAM. La causa del apagado requeriría correlacionar también los registros del anfitrión. [Diagnóstico](evidencias/29-diagnostico-vm3.txt) |
| Túnel o interfaz sin respuesta | Comprueba SSH, `systemctl is-active bigdata-interfaces bigdata-tunel`, la dirección privada, el socket del servicio y por último el túnel de Windows. Spark expone su interfaz mientras vive la aplicación. |

**Después de arrancar las tres VM**, comprueba en este orden la red privada, los contenedores Compose, los tres DataNodes, los tres NodeManagers, las réplicas Kafka, los tres nodos Trino, la lectura de Gold y los cuatro tableros. Si necesitas recibir eventos nuevos, comprueba también el proceso continuo y el último commit del checkpoint. Para exponer el proyecto usa la [guía completa](GUIA_DEMOSTRACION_COMPLETA.md). Para entregar los resultados, reúne los registros y las capturas con la fecha, nodo, entrada y salida. [Evidencias por etapa](evidencias/README.md) · [Rúbrica y entregables del enunciado](GUIA_BIGDATA.md#entrega-y-evaluación)


## 13. Publicar el dashboard en vivo y operar los servicios nuevos

**VM1, después del paso 11.** Comprueba que el generador y el lector estén activos y que haya filas recientes:

```bash
cd ~/bigdata-academico
bash infra/en-vivo.sh estado
python3 academico/trino_consultar.py --sql \
  'SELECT inicio,tipo,eventos FROM iceberg.gold.actividad_minuto ORDER BY inicio DESC LIMIT 5'
bash infra/en-vivo.sh tablero
```

El comando `tablero` utiliza la cuenta `academico` configurada, crea o actualiza el dataset virtual y publica **Actividad académica en vivo**. Muestra cuatro KPI y tres gráficos. Su fuente selecciona los minutos recientes de Gold en UTC y se refresca cada 30 segundos.

Para operar el flujo:

```bash
# Comprobar ambos servicios
bash infra/en-vivo.sh estado

# Detener solo la generación. El lector termina los mensajes pendientes.
bash infra/en-vivo.sh detener

# Reanudar generación y asegurar que el lector está iniciado
bash infra/en-vivo.sh iniciar
```

Para cambiar a un evento nuevo por segundo:

```bash
EVENTO_INTERVALO=1 bash infra/en-vivo.sh iniciar
```

El generador permanece activo aunque cierres SSH. `Ctrl+C` en una vista de registros o en un observador Kafka termina esa vista. El detalle de la demostración, los observadores de VM2/VM3 y las consultas por capa están en la [guía completa](GUIA_DEMOSTRACION_COMPLETA.md).

## 14. Acceso desde Windows y aceptación del despliegue

Abre el túnel completo del [paso 2 de la guía de demostración](GUIA_DEMOSTRACION_COMPLETA.md#2-windows-conectar-las-terminales-y-abrir-el-túnel). Esa ventana queda abierta mientras utilizas las interfaces. Los puertos locales son:

| Servicio | Enlace desde Windows |
| --- | --- |
| Superset | [18090](http://127.0.0.1:18090/) |
| Dashboard en vivo | [Actividad académica en vivo](http://127.0.0.1:18090/superset/dashboard/academico-en-vivo/) |
| MinIO | [19001](http://127.0.0.1:19001/) |
| HDFS | [19870](http://127.0.0.1:19870/dfshealth.html) |
| YARN | [18088](http://127.0.0.1:18088/cluster/nodes) |
| Trino | [18080](http://127.0.0.1:18080/ui/) |
| Spark continuo | [14040](http://127.0.0.1:14040/StreamingQuery/) |

Las nueve interfaces de los nodos y los cinco dashboards tienen sus enlaces y pasos de entrada en el [apartado de interfaces](GUIA_DEMOSTRACION_COMPLETA.md#3-windows-entrar-a-las-interfaces-paso-a-paso).

Completa la aceptación con estos resultados:

| Componente | Criterio de salida | Dónde comprobar |
| --- | --- | --- |
| Carpetas y red | Tres carpetas, IP privadas correctas y túneles activos. | Las tres VM. |
| Compose | 12 servicios en VM1 con el complemento activo, 4 en VM2 y 4 en VM3. | `docker ps` y `bash infra/en-vivo.sh estado` en VM1. |
| HDFS | Tres DataNodes y archivo de prueba HEALTHY con réplica 3. | `bash infra/verificar-cluster.sh hadoop` en VM1. |
| YARN | Tres nodos RUNNING y ETL FINISHED/SUCCEEDED. | Interfaz YARN y registro del paso 9. |
| Kafka | Tres votantes y tres réplicas en ISR por partición. | `bash infra/verificar-cluster.sh kafka` en VM1. |
| Fuente | 199.368 eventos sintéticos únicos validados. | `python3 academico/verificar.py datos/bronze` en VM1. |
| Lakehouse | Cinco tablas Silver del ETL, cinco Gold del ETL y tablas de streaming. | Catálogo Trino, DDL y MinIO. |
| SQL | Diez consultas documentadas con resultados. | Archivo SQL ejecutado desde VM2. |
| Histórico | Cuatro dashboards, cada uno con dos KPI y tres gráficos. | Superset. |
| Continuo | Nuevos eventos LIVE, microlotes terminados, Gold reciente y quinto dashboard actualizado. | VM1, observadores VM2/VM3, Spark y Superset. |
| Repositorio | Verificador CORRECTO en la copia completa y archivos localizados. | Apartado 16. |

Los conteos brutos cambian al mantener activo el generador. Para deduplicación compara el mismo prefijo de sesión y considera el avance de los microlotes. La participación de VM3 en HDFS, Kafka y Trino se comprueba individualmente. Sus 256 MiB asignados a YARN no alojan los ejecutores de 1.024 MiB del ETL documentado.

## 15. Reinicio, persistencia y respaldo

### 15.1. Reiniciar y recuperar la operación existente

Después de arrancar las tres VM, ejecuta en cada una:

```bash
cd ~/bigdata-academico
systemctl is-active bigdata-interfaces bigdata-tunel
ip -br -4 addr show lo
if docker ps -q >/dev/null 2>&1; then d() { docker "$@"; }; else d() { sudo docker "$@"; }; fi
d ps --filter label=com.docker.compose.project=bigdata-academico \
  --format 'table {{.Names}}\t{{.Status}}'
```

Cuando la red, HDFS, YARN y Kafka respondan, comprueba en VM1:

```bash
bash infra/en-vivo.sh estado
d logs --tail 5 bigdata-academico-generador
d logs --tail 100 bigdata-academico-streaming 2>&1 \
  | grep -E 'STREAMING_ACTIVO|MICROLOTE'
python3 academico/trino_consultar.py --sql \
  'SELECT node_id,state FROM system.runtime.nodes ORDER BY node_id'
```

Si los servicios continuos estaban detenidos de forma explícita, utiliza `bash infra/en-vivo.sh iniciar` para reanudarlos. Conserva el checkpoint y los volúmenes. Comprueba las réplicas y abre los dashboards como en la aceptación del apartado 14.

### 15.2. Qué debe contener un respaldo

| Estado | Ubicación que debe respaldarse |
| --- | --- |
| Fuentes, aplicaciones y configuración | Carpetas del proyecto de cada VM. |
| Credenciales de aplicación | `infra/.env` de VM1 y `infra/.env.trino` de VM2/VM3, dentro de un respaldo privado. |
| Avance del lector | `estado/streaming` de VM1. |
| Almacenamiento y catálogo | Volúmenes Docker de NameNode, DataNodes, Kafka, MinIO y PostgreSQL. |
| Dashboards | Volumen Docker de Superset. |
| Red privada | Configuración y claves de túnel de `/etc/bigdata-academico`, junto con las configuraciones SSH de la VM. |

Para localizar los volúmenes en cada nodo:

```bash
d volume ls --filter label=com.docker.compose.project=bigdata-academico
d inspect bigdata-academico-datanode-1 bigdata-academico-kafka-1 \
  --format '{{.Name}}{{println}}{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}'
```

Un respaldo consistente del clúster requiere detener la generación, dejar terminar los pendientes y detener el lector antes de capturar el estado. Para copiar los volúmenes con los servicios detenidos, coordina una ventana de mantenimiento en las tres VM. Conserva los nombres de volumen, la configuración y el checkpoint correspondientes a la misma captura.

Para restaurar, utiliza hosts limpios, recupera configuración y volúmenes antes del arranque, respeta los IDs de Kafka y el inventario de las VM, recupera el checkpoint y sigue el orden red → almacenamiento/catálogo → Hadoop/Kafka → Trino → Spark → Superset. Comprueba la aceptación del apartado 14 antes de habilitar otra vez el generador. El repositorio público documenta la instalación y las evidencias. Los volúmenes vivos y las claves pertenecen al respaldo privado.

## 16. Entrega pública e inventario

El [mapa del repositorio](docs/ESTRUCTURA_DEL_REPOSITORIO.md) localiza fuentes, datos, configuraciones, documentos y evidencias. El verificador se ejecuta en la carpeta completa de Windows o en la copia completa `entrega` de VM1.

**En Windows, después de cambiar deliberadamente los archivos y revisarlos:**

```powershell
Set-Location -LiteralPath 'C:\Users\KEVIN ZAPANA\Desktop\big_data_proy'
python scripts/verificar_repositorio.py --actualizar-inventario
if ($LASTEXITCODE) { throw 'No se pudo preparar el inventario.' }
python scripts/verificar_repositorio.py
if ($LASTEXITCODE) { throw 'La verificación del repositorio falló.' }
git status --short --branch
```

Para empaquetar únicamente los archivos públicos inventariados y transferirlos a la copia documental de VM1:

```powershell
$archivosEntrega = @((Import-Csv docs/INVENTARIO_REPOSITORIO.csv).ruta)
$archivosEntrega += 'docs/INVENTARIO_REPOSITORIO.csv'
$paqueteEntrega = Join-Path $env:TEMP ("bigdata-entrega-" + [guid]::NewGuid() + ".tgz")
tar -czf $paqueteEntrega @archivosEntrega
if ($LASTEXITCODE) { throw 'Falló el paquete de entrega.' }
ssh -p 2222 kevin@26.198.56.191 'mkdir -p ~/bigdata-academico/auditoria ~/bigdata-academico/entrega'
if ($LASTEXITCODE) { throw 'Falló la preparación de la copia documental.' }
scp -P 2222 $paqueteEntrega kevin@26.198.56.191:bigdata-academico/auditoria/entrega-documental.tgz
if ($LASTEXITCODE) { throw 'Falló la transferencia de la entrega.' }
ssh -p 2222 kevin@26.198.56.191 'cd ~/bigdata-academico/entrega && tar -xzf ../auditoria/entrega-documental.tgz && python3 scripts/verificar_repositorio.py'
if ($LASTEXITCODE) { throw 'La copia de entrega no superó la verificación.' }
```

Este paquete incluye fuentes sintéticas y documentos y excluye credenciales, Git, volúmenes, checkpoint y registros privados. Ejecutar desde la copia documental el verificador no exige crear allí otro repositorio Git.

En Ubuntu de VM1 puedes mostrar ambos entregables con:

```bash
cd /home/kevin/bigdata-academico/entrega
less GUIA_INSTALACION_PASO_A_PASO.md
```

Pulsa `q` y abre el mapa:

```bash
less docs/ESTRUCTURA_DEL_REPOSITORIO.md
```

La comprobación de esta actualización está en [evidencias/40-manual-y-repositorio.json](evidencias/40-manual-y-repositorio.json).
