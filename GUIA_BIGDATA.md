# Guía del proyecto Big Data

Esta guía traduce el [enunciado de tres páginas](proyecto%20Bigdata.pdf) en una secuencia de trabajo y pruebas de aceptación. Las IP, los roles y el último estado conocido de SSH están en [AGENTS.md](AGENTS.md).

Para exponer el sistema ya instalado, abre la [guía de defensa por máquina](GUIA_DEFENSA_POR_VM.md). Incluye las ubicaciones físicas, los enlaces de cada nodo, los comandos que puedes ejecutar y la evidencia de cada criterio. Para reconstruir el despliegue, sigue la [instalación paso a paso](GUIA_INSTALACION_PASO_A_PASO.md).

## Qué hay que construir

Una plataforma distribuida en tres VM Ubuntu Server interconectadas con Docker Engine y Docker Compose. Debe integrar Hadoop HDFS y YARN, Kafka, Spark, MinIO, Apache Iceberg, Hive Metastore, Trino y Apache Superset. La demostración debe conectar la captura por archivos y eventos con el procesamiento por lotes y en tiempo real, el almacenamiento en Bronze, Silver y Gold, las consultas y los dashboards.

El equipo eligió **Sistema académico** (PDF, §2). Los datos cubrirán estudiantes, inscripciones, materias, calificaciones y asistencia. El análisis incluirá retención y rendimiento académico. Antes de diseñar los datasets, identifica las preguntas académicas, las fuentes, las claves de unión y los indicadores que aparecerán en los dashboards.

## Secuencia de implementación propuesta

### 1. Conectividad y despliegue

- Verifica identidad, acceso SSH, CPU, RAM, disco y disponibilidad de Docker y Compose en cada VM. Si falla el acceso, identifica la etapa observada (TCP, saludo SSH o autenticación). Comprueba también la comunicación entre las VM y desde los contenedores que actuarán como clientes.
- Crea una carpeta dedicada al proyecto en cada VM y registra su ruta. Coloca en esa carpeta el Compose y las configuraciones correspondientes a la máquina.
- Antes de instalar los servicios del proyecto, registra los nombres, identificadores y puertos publicados de los contenedores activos de cada VM. Detén esos contenedores con `docker stop` y comprueba su estado con `docker ps`. Conserva contenedores, imágenes y volúmenes para poder recuperar el estado anterior.
- Revisa los puertos TCP y UDP ocupados en cada host después de detener los contenedores. Arma un mapa por VM con servicio, dirección de escucha, protocolo, puerto interno, puerto publicado y clientes que lo necesitan. Conserva los puertos de acceso SSH. Resuelve las colisiones en cada VM antes de iniciar el despliegue. Un mismo número de puerto puede usarse en VM distintas.
- Con la preparación completada en las tres VM, instala Docker Engine y Compose donde hagan falta y despliega los servicios con un archivo Compose por máquina. Documenta versiones, volúmenes persistentes y nombres anunciados. Valida cada archivo con `docker compose config`. Tras el arranque, verifica los puertos publicados, el estado de los contenedores y que los clientes alcancen los servicios y sus direcciones anunciadas, incluidas las conexiones entre VM.
- Comprueba que HDFS registre los tres DataNodes y permita escribir y leer un archivo de prueba. Comprueba que YARN registre los tres NodeManagers y guarda el resultado. Una vez disponible Spark, ejecuta al menos una aplicación sobre YARN y registra su ID, estado final y resultado.
- Comprueba que Kafka en modo KRaft tenga sus tres brokers operativos y que un cliente pueda producir y consumir un evento de prueba. Verifica que Trino registre a los Workers de VM2 y VM3. Comprueba el acceso de Spark y Trino al catálogo de Hive Metastore y al almacenamiento de MinIO con una tabla Iceberg de prueba.

### 2. Archivos, eventos y capas Medallion

| Capa | Requisito y evidencia |
| --- | --- |
| Bronze | Conserva las fuentes originales según el dominio, incluidos los archivos CSV y JSON y los eventos de Kafka. Documenta origen, esquema, ubicación y conteos de ingreso. |
| Silver | Usa Spark para validar, tratar nulos y duplicados, transformar tipos e integrar fuentes con JOIN. Gestiona los resultados con Iceberg y usa de preferencia Parquet con Snappy. Documenta reglas y compara conteos antes y después de las transformaciones. |
| Gold | Publica al menos cinco datasets analíticos del dominio, con métricas, indicadores y agregaciones. Documenta la granularidad, los campos clave y la procedencia de cada dataset a partir de Silver. Comprueba que se puedan consultar desde Trino. |

- Desarrolla en Python el generador, los productores y los consumidores. Usa eventos JSON y topics vinculados al dominio. Define un identificador de evento y una marca temporal que permitan demostrar deduplicación y agregación por ventanas.
- Genera al menos **100.000 eventos sintéticos** y demuestra su consumo y procesamiento con Spark Structured Streaming. Verifica recepción, validación, transformación, deduplicación y cálculo de indicadores con ventanas temporales. Integra los resultados en el Data Lake. Conserva evidencia de eventos generados, producidos y procesados junto con resultados de las ventanas. Si los conteos difieren, explica los descartes, duplicados o eventos pendientes según el diseño.
- Desarrolla aplicaciones Spark para ETL distribuido, Spark SQL, escritura de Parquet, creación y procesamiento de tablas Iceberg y streaming. Documenta la aplicación que se ejecutó en YARN y conserva evidencias de la transición Bronze → Silver → Gold.

### 3. Consultas y visualización

- Configura Trino para consultar las tablas Iceberg de Gold usando Hive Metastore y MinIO. Entrega al menos **diez consultas analíticas documentadas**. En conjunto deben cubrir JOIN, CTE, agregaciones, subconsultas, funciones de ventana y análisis temporal. Registra qué pregunta responde cada consulta, los datasets que utiliza y un resultado verificable.
- Conecta Superset a Trino y construye al menos **cuatro dashboards funcionales** con indicadores, tendencias, comparaciones y métricas del dominio. Cada dashboard debe describir su propósito y los datos utilizados. Comprueba que los gráficos carguen con los datos de Gold y que los resultados concuerden con las consultas de referencia.

## Entrega y evaluación

Antes de la defensa, reúne los siguientes entregables del PDF (§6). La documentación de pruebas debe indicar el entorno, la entrada, el resultado y la evidencia. Para el informe de rendimiento y recursos, registra el volumen procesado, el tiempo de ejecución y el consumo observado de CPU, RAM y disco con el entorno de prueba identificado.

- Documento de arquitectura y diagramas de infraestructura.
- Tres archivos Docker Compose y sus configuraciones, uno por VM.
- Scripts de instalación, configuración y verificación.
- Código Python de productores, consumidores y generador de eventos.
- Aplicaciones Spark y Structured Streaming.
- Evidencias de Bronze, Silver y Gold.
- Tablas Parquet e Iceberg.
- Diez consultas SQL analíticas documentadas.
- Cuatro dashboards funcionales.
- Informe de pruebas, rendimiento y uso de recursos.
- Manual de instalación y despliegue.
- Repositorio organizado del proyecto.
- Demostración funcional y defensa técnica.

| Criterio del PDF (§7) | Puntos |
| --- | ---: |
| Infraestructura distribuida y Hadoop | 20 |
| Data Lake, Medallion, Iceberg y Parquet | 20 |
| Kafka, Spark y procesamiento en tiempo real | 20 |
| Consultas analíticas SQL y Trino | 15 |
| Dashboards Superset | 10 |
| Documentación, pruebas y defensa | 15 |
| **Total** | **100** |

Para la demostración, muestra los nodos registrados, sigue un archivo y un evento desde sus fuentes hasta Gold, ejecuta SQL sobre las tablas resultantes y abre los dashboards en Superset. Ten a mano las evidencias de los 100.000 eventos, las cinco salidas Gold, las diez consultas, los cuatro dashboards y la aplicación ejecutada en YARN.

## Archivos para la entrega

| Entregable | Dónde revisarlo |
| --- | --- |
| Arquitectura y conectividad | [Topología de las tres VM y flujo de datos](infra/README.md#red-y-componentes) |
| Instalación y despliegue | [Manual](infra/README.md) y Compose de [VM1](infra/compose.vm1.yml), [VM2](infra/compose.vm2.yml) y [VM3](infra/compose.vm3.yml) |
| Datos y capas del Lakehouse | [Fuentes, reglas Spark y tablas Gold](academico/README.md) |
| Consultas analíticas | [Diez consultas documentadas](academico/consultas.sql) y [resultados](evidencias/20-streaming-y-sql.txt) |
| Dashboards | [Indicadores y decisiones por tablero](academico/README.md#tableros-para-la-toma-de-decisiones) y [prueba en navegador](evidencias/31-superset-tableros.txt) |
| Pruebas y rendimiento | [Registro y capturas de la defensa](evidencias/README.md), [recursos de las tres VM](evidencias/22-recursos.txt) y [ETL en YARN](evidencias/25-etl-academico-yarn.txt) |

Abre las interfaces con el reenvío SSH del manual y usa las capturas para mostrar el ETL, el microlote en vivo y los indicadores de Superset. [Acceso desde Windows](infra/README.md#abrir-las-interfaces-desde-windows)
