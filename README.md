# Entrega del sistema académico Big Data

Repositorio: [kzapanacabrera/big_data_proyecto](https://github.com/kzapanacabrera/big_data_proyecto), rama `main`.

Este es el índice de la entrega. La plataforma está desplegada en tres VM Ubuntu y sus archivos de desarrollo, datos originales, documentación y evidencias se guardan en esta carpeta. La revisión del **30 de noviembre de 2026, hora de Bolivia**, comprobó los tres nodos y sus servicios. Los detalles de esa revisión están en el [informe de verificación](docs/VERIFICACION_ENTREGA.md). La extensión continua y su quinto dashboard se comprobaron el **1 de diciembre** y están en la [guía del flujo en vivo](GUIA_STREAMING_CONTINUO.md).

## Qué abrir primero

- Para entregar el informe académico, abre [el documento Word de 48 páginas](Informe_del_sistema_academico_Big_Data.docx).
- Para localizar cada requisito del PDF, usa la tabla de entregables de esta página.
- Para exponer y ejecutar pruebas, sigue la [guía de defensa por VM](GUIA_DEFENSA_POR_VM.md).
- Para coordinar una prueba completa entre los tres operadores, usa la [demostración paso a paso por VM](GUIA_DEMOSTRACION_COMPLETA.md).
- Para generar mensajes continuamente y verlos llegar a Superset, usa la [guía del flujo en vivo](GUIA_STREAMING_CONTINUO.md).
- Para reproducir la instalación, sigue el [manual paso a paso](GUIA_INSTALACION_PASO_A_PASO.md).
- Para localizar y comprobar los archivos, abre el [mapa del repositorio](docs/ESTRUCTURA_DEL_REPOSITORIO.md) y su [inventario SHA-256](docs/INVENTARIO_REPOSITORIO.csv).
- Para continuar con otra IA, utiliza el [contexto del proyecto](CONTEXTO_PARA_OTRA_IA.md).

## Carpetas de Windows y Ubuntu

La raíz local es `C:\Users\KEVIN ZAPANA\Desktop\big_data_proy`. Los enlaces de este índice parten de esa carpeta.

| Máquina | Carpeta del proyecto en Ubuntu | Función |
| --- | --- | --- |
| VM1 · `26.198.56.191:2222` · kevin | `/home/kevin/bigdata-academico` | Coordinadores HDFS, YARN y Trino, trabajador Hadoop, broker 1, MinIO, PostgreSQL, Hive y Superset. Lanzamiento de Spark y generación de datos. |
| VM2 · `26.114.70.108:2222` · logan | `/home/logan/bigdata-academico` | DataNode, NodeManager, broker 2, worker Trino y cliente SQL. |
| VM3 · `26.32.88.239:4444` · ubuntu | `/home/ubuntu/bigdata-academico` | DataNode, NodeManager, broker 3 y worker Trino. |

Dentro de las rutas Ubuntu, `infra/` guarda la definición del nodo. En VM1, `academico/` guarda los programas, `datos/bronze/` los originales, `estado/streaming/` el checkpoint y `auditoria/` los registros. VM2 conserva el cliente y las consultas SQL en `academico/`. VM3 ejecuta los servicios definidos en `infra/`.

### Copia documental para mostrar desde Ubuntu

La carpeta `/home/kevin/bigdata-academico/entrega` de VM1 reúne una copia de los archivos locales de entrega, incluido el Word, las guías, los tres Compose, el código, las fuentes sintéticas, las muestras Parquet y las evidencias. Su `README.md` sirve como índice desde Ubuntu. Los archivos fuente de esta copia representan la versión de entrega documentada. Los servicios en ejecución utilizan las carpetas del proyecto indicadas en la tabla anterior.

Desde la consola de VM1 puedes abrir el índice con `less /home/kevin/bigdata-academico/entrega/README.md`, listar los documentos con `ls -lh /home/kevin/bigdata-academico/entrega` y consultar las pruebas en su subcarpeta `evidencias/`. Word y las imágenes se pueden abrir mediante un cliente gráfico conectado a esa carpeta. La terminal permite listar los archivos y leer los textos y el código.

## Los trece entregables

| Entregable del PDF | Ubicación en la carpeta de Windows | Ubicación o comprobación en Ubuntu |
| --- | --- | --- |
| 1. Arquitectura y diagramas | [Topología y flujo](infra/README.md#red-y-componentes) y [Word](Informe_del_sistema_academico_Big_Data.docx), páginas 3 a 7 | Configuración real de cada nodo en `infra/nodos/vmN.env`, `infra/hadoop/iniciar.sh` y `infra/trino/config/`. IP privadas `10.77.36.11`, `.12` y `.13`. |
| 2. Tres Compose y configuraciones | [VM1](infra/compose.vm1.yml), [VM2](infra/compose.vm2.yml), [VM3](infra/compose.vm3.yml), [servicios compartidos](infra/servicios-comunes.yml) y [variables por nodo](infra/nodos) | En cada VM, `infra/compose.vmN.yml` y `infra/nodos/vmN.env`. Los tres Compose se validaron y sus hashes coinciden con las copias locales. |
| 3. Scripts de instalación y verificación | [Carpeta infra](infra) y [manual de uso](GUIA_INSTALACION_PASO_A_PASO.md) | En VM1 se conserva el conjunto de scripts en `infra/`. VM2 y VM3 conservan los scripts y configuración necesarios para sus servicios. Consulta el inventario remoto en los registros `35-entrega-vmN.txt`. |
| 4. Generador, productor y consumidor Python | [Faker](academico/generar.py), [validador](academico/verificar.py), [publicar y consumir Kafka](academico/kafka_eventos.py), [generador permanente](academico/generar_continuo.py), [lote de defensa](academico/eventos_defensa.py) y [requisitos](academico/requirements.txt) | VM1, `academico/`. La imagen `bigdata-academico/kafka-cliente:2.12.2` ejecuta el productor y el consumidor. |
| 5. Spark y Structured Streaming | [ETL](academico/spark_lotes.py), [streaming](academico/spark_streaming.py) y [lanzador](infra/ejecutar-spark-vm1.sh) | VM1, `academico/` e `infra/ejecutar-spark-vm1.sh`. El ETL usa YARN. El lector continuo usa `local[2]` en VM1. Checkpoint en `estado/streaming/`. |
| 6. Evidencias Bronze, Silver y Gold | [Originales](datos/bronze), [prueba de capas](evidencias/35-entrega-catalogo.json), [registro del clúster](evidencias/35-entrega-cluster.txt) y [capturas](evidencias/capturas) | Originales en MinIO `s3://bronze/academico/`. Tablas `iceberg.bronze`, `iceberg.silver` y `iceberg.gold` consultables por Trino. Entrada HDFS `/academico/defensa/bronze`. |
| 7. Parquet e Iceberg | [Dos muestras con metadatos](datos/muestras-lakehouse), [su procedencia](datos/muestras-lakehouse/procedencia.json) e [inventario de tablas y archivos](evidencias/35-entrega-catalogo.json) | MinIO en VM1. La revisión del 30 de noviembre registró 13 tablas Parquet/Snappy con metadatos Iceberg. La extensión continua añade `iceberg.gold.actividad_minuto`. Hive conserva el catálogo y Trino permite consultar `$files`. Las muestras locales corresponden a estudiantes Silver y matrícula Gold. |
| 8. Diez consultas documentadas | [SQL completo](academico/consultas.sql), [cliente](academico/trino_consultar.py) y [resultados actuales](evidencias/35-entrega-sql.txt) | VM1 y VM2, `academico/consultas.sql` y `academico/trino_consultar.py`. Las diez se volvieron a ejecutar desde VM2. |
| 9. Cuatro dashboards | [Programa de creación](academico/dashboards.py), [exportación nativa](academico/superset/dashboards-academicos.zip) y [verificación de los 20 elementos](evidencias/35-entrega-dashboards.json) | Servicio Superset en VM1, `127.0.0.1:8090`. Persistencia en el volumen `bigdata-academico_superset`. Cada tablero histórico tiene dos KPI y tres gráficos. El quinto tablero en vivo añade cuatro KPI y tres gráficos. |
| 10. Informe de pruebas y recursos | [Verificación actual](docs/VERIFICACION_ENTREGA.md), [recursos iniciales](evidencias/22-recursos.txt), registros por VM `35-entrega-vmN.txt` y [ETL histórico](evidencias/25-etl-academico-yarn.txt) | Registros en `auditoria/` de cada VM. El informe actual enlaza las lecturas de CPU, RAM, disco, aplicaciones y consultas. |
| 11. Manual de instalación | [Manual actualizado al 1 de diciembre](GUIA_INSTALACION_PASO_A_PASO.md) y [arquitectura e infraestructura](infra/README.md) | Los comandos señalan en cuál VM ejecutarse. Los archivos privados de configuración permanecen en las cuentas Ubuntu. |
| 12. Repositorio organizado | [Mapa del repositorio](docs/ESTRUCTURA_DEL_REPOSITORIO.md), [inventario](docs/INVENTARIO_REPOSITORIO.csv), [verificador](scripts/verificar_repositorio.py), Git local e índice por carpetas | Un proyecto en la cuenta correspondiente de cada VM. Las rutas que utiliza el despliegue están documentadas en este índice. |
| 13. Demostración y defensa | [Guía completa de demostración](GUIA_DEMOSTRACION_COMPLETA.md), [Word](Informe_del_sistema_academico_Big_Data.docx), [ETL distribuido](evidencias/25-etl-academico-yarn.txt) y [prueba de eventos nuevos](evidencias/32-streaming-defensa-final.txt) | El túnel desde Windows abre las interfaces de las tres VM. La prueba de YARN actual y la recuperación del streaming están documentadas en el [informe de verificación](docs/VERIFICACION_ENTREGA.md). |

## Organización de los archivos

```text
big_data_proy/
├── README.md                              Índice de los entregables
├── proyecto Bigdata.pdf                    Consigna académica
├── Informe_del_sistema_academico_Big_Data.docx
├── GUIA_BIGDATA.md                         Requisitos y rúbrica
├── GUIA_INSTALACION_PASO_A_PASO.md          Instalación detallada
├── GUIA_DEMOSTRACION_COMPLETA.md            Defensa actual y comandos por VM
├── GUIA_STREAMING_CONTINUO.md               Generador y tablero en vivo
├── GUIA_DEFENSA_POR_VM.md                   Demostración y comandos
├── CONTEXTO_PARA_OTRA_IA.md                 Continuidad del trabajo
├── AGENTS.md y .agents/                    Memoria e instrucciones
├── infra/                                 Compose, Dockerfiles y scripts
│   ├── compose.vm1.yml, compose.vm2.yml y compose.vm3.yml
│   ├── compose.en-vivo.yml y en-vivo.sh     Servicios continuos de VM1
│   ├── nodos/                             Configuración por VM
│   └── hadoop/, hive/, trino/ y superset/   Configuración de servicios
├── academico/                             Python y SQL
│   └── superset/dashboards-academicos.zip   Exportación de cuatro tableros
├── datos/
│   ├── bronze/                            Siete fuentes originales
│   └── muestras-lakehouse/                 Parquet y metadatos recuperados
├── docs/
│   ├── ESTRUCTURA_DEL_REPOSITORIO.md        Mapa de archivos y rutas Ubuntu
│   ├── INVENTARIO_REPOSITORIO.csv           Rutas, tamaños y SHA-256
│   └── VERIFICACION_ENTREGA.md             Revisión del 30 de noviembre
├── scripts/
│   └── verificar_repositorio.py             Verificación de la entrega
├── .gitignore y .gitattributes              Configuración del Git local
└── evidencias/
    ├── README.md                          Índice histórico
    ├── 35-entrega-*                       Revisión del 30 de noviembre
    └── capturas/                          Imágenes documentadas
```

## Abrir las interfaces

El tablero [Actividad académica en vivo](http://127.0.0.1:18090/superset/dashboard/academico-en-vivo/) añade cuatro KPI y tres gráficos sobre los últimos quince minutos. Su productor y su lector Spark son servicios del complemento [Compose en vivo](infra/compose.en-vivo.yml) de VM1. La [guía de operación](GUIA_STREAMING_CONTINUO.md) documenta su arranque, parada y verificación.

Abre primero el túnel completo de la [guía de demostración](GUIA_DEMOSTRACION_COMPLETA.md#2-windows-conectar-las-terminales-y-abrir-el-túnel). Después usa [Superset](http://127.0.0.1:18090/), [MinIO](http://127.0.0.1:19001/), [HDFS](http://127.0.0.1:19870/dfshealth.html), [YARN](http://127.0.0.1:18088/cluster/nodes), [Trino](http://127.0.0.1:18080/ui/) y [Spark](http://127.0.0.1:14040/StreamingQuery/).

Las contraseñas de servicios se gestionan en `~/bigdata-academico/infra/.env` de VM1. La cuenta de Superset es `academico`. El lector de streaming debe estar activo para que aparezca su UI.

El Word conserva el contenido de las pruebas realizadas al prepararlo el 29 de noviembre. La revisión del 30 de noviembre y los archivos incorporados después se consultan desde este índice.

## Comprobar los dos entregables documentales

El manual de instalación y el repositorio organizado se localizan desde este índice y desde `entrega/` en Ubuntu de VM1. En Windows, ejecuta desde esta carpeta:

```powershell
python scripts/verificar_repositorio.py
git status --short --branch
```

El resultado `CORRECTO` valida los archivos requeridos, las diez consultas y el inventario público. Las pruebas de servicios se realizan con la guía de demostración. [Mapa y criterios de organización](docs/ESTRUCTURA_DEL_REPOSITORIO.md) · [Registro de esta actualización](evidencias/40-manual-y-repositorio.json)
