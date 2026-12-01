# Evidencias del despliegue

Los registros de texto contienen las salidas de las verificaciones. Las capturas muestran VirtualBox, los registros recuperados o las interfaces web abiertas durante la defensa de prueba.

| Paso | Evidencia | Resultado |
| --- | --- | --- |
| Preparación | [Docker en las tres VM](01-docker-resumen.txt) y [captura](capturas/01-preparacion-docker.jpg) | Se creó la carpeta del proyecto en cada VM, se verificó que Docker estaba sin contenedores activos y se ejecutó `hello-world` en las tres. |
| Puertos iniciales | [Registro de red y puertos](04-red-y-puertos.txt) | Inventario de sockets antes del arranque de los servicios del proyecto. |
| Datos | [Verificación local de Faker](03-datos-faker.txt), [captura](capturas/03-datos-faker.jpg) y [verificación en VM1](09-datos-faker-vm1.txt) | 199.368 eventos únicos con integridad referencial, orden temporal y calificaciones verificadas. |
| Bronze en MinIO | [Pruebas de PostgreSQL y MinIO](02-servicios-vm1.txt), [objetos y hashes](12-bronze-minio.txt) y [captura](capturas/02-servicios-y-bronze.jpg) | Se guardaron y se leyeron de vuelta los siete archivos originales. Cada SHA-256 coincidió. |
| Red privada | [Pruebas entre VM](05-red-privada.txt), [captura](capturas/05-red-privada.jpg) y [prueba de versiones](06-versiones-trabajadores.txt) | Enlaces privados entre las tres VM, imágenes de Hadoop y Kafka comprobadas en VM2 y VM3. |
| Recuperación de VM1 | [Captura de la consola de VirtualBox](capturas/07-consola-vm1.png) | La consola registró bloqueos temporales del kernel mientras se compilaba MinIO. VM1 recuperó el acceso SSH por sí sola antes del reinicio autorizado. |
| Carga de VM1 | [Captura del nuevo bloqueo temporal](capturas/19-estado-vm1.png) | La consola registró otros bloqueos durante la preparación de imágenes. Se pausó la compilación de Superset para dejar recursos al clúster. |
| Hadoop | [Coordinación en VM1](08-vm1-coordinacion.txt), [prueba del clúster](10-hadoop.txt) y [captura](capturas/10-hadoop-y-hive.jpg) | Tres DataNodes vivos, tres NodeManagers registrados y lectura de un archivo escrito en HDFS. |
| Spark en YARN | [Resultado de la aplicación](14-spark-yarn.txt) y [captura](capturas/14-spark-yarn.jpg) | Spark Pi terminó con estado `SUCCEEDED`. El ApplicationMaster se ejecutó en VM2 y el ejecutor en VM1. |
| Kafka | [Prueba del quorum y del topic](11-kafka.txt) y [captura](capturas/11-kafka.jpg) | Tres brokers, tres particiones y tres réplicas sincronizadas por partición en la prueba. |
| Eventos Kafka | [Publicación y lectura](15-publicacion-kafka.txt) y [captura](capturas/16-kafka-silver-gold.jpg) | Kafka confirmó 199.368 entregas en la publicación verificada y se leyeron 199.368 identificadores únicos. |
| Catálogo | [Prueba de Hive Metastore](13-hive-metastore.txt) y [captura](capturas/10-hadoop-y-hive.jpg) | Puerto Thrift alcanzable desde VM1 y 83 tablas de catálogo en PostgreSQL. |
| Trino | [Consultas de verificación](17-trino.txt) y [captura](capturas/17-nodos-trino.jpg) | Coordinador y dos trabajadores activos. Consulta de esquemas del catálogo Iceberg ejecutada. |
| Spark por lotes | [Publicación y lectura desde Trino](16-spark-lotes.txt) y [captura](capturas/16-kafka-silver-gold.jpg) | Cinco tablas Silver, cinco datasets Gold y 199.368 filas en la tabla Silver de eventos. |
| Superset | [Verificación de los cuatro dashboards](18-superset.txt) y [captura](capturas/18-dashboards-superset.jpg) | Los dashboards de matrícula, rendimiento, asistencia y retención devolvieron datos de Trino. |
| Streaming y SQL | [Conteos y diez consultas](20-streaming-y-sql.txt) y [captura](capturas/20-streaming-y-sql.jpg) | Spark procesó 341.487 mensajes y dejó 199.368 eventos únicos y 108 ventanas Gold. Trino ejecutó las diez consultas desde VM2. |
| Recursos | [Medición de Docker y Spark](22-recursos.txt) | CPU, memoria y disco de las tres VM, con los tiempos de Spark obtenidos de su registro. |
| Puertos finales | [Contenedores y puertos](23-servicios-y-puertos.txt) | Comprobación de los servicios publicados por cada VM y del puerto de administración SSH. |
| Dashboards para la defensa | [Registro de apertura](24-dashboards-abiertos.txt) y capturas de [matrícula](capturas/24-superset-matricula.png), [rendimiento](capturas/24-superset-rendimiento.png), [asistencia](capturas/24-superset-asistencia.png) y [retención](capturas/24-superset-retencion.png) | Los cuatro dashboards mostraron sus gráficos antes de publicar el lote en vivo. |
| ETL académico en YARN | [Registro de la aplicación y tareas por nodo](25-etl-academico-yarn.txt) y [captura de YARN](capturas/25-yarn-etl-academico.png) | La aplicación `application_1795911478566_0001` terminó con `SUCCEEDED`. VM1 ejecutó 81 tareas y VM2, 11. Publicó cinco tablas Silver y cinco datasets Gold. |
| Streaming en vivo | [Kafka y resultados en Trino](26-streaming-en-vivo.txt) y [captura de Spark](capturas/26-spark-streaming.png) | Kafka confirmó 10 mensajes nuevos. Spark los procesó en el microlote 1 y dejó 8 eventos únicos en Silver. Gold registró una ausencia y una nota media de 77,5 en la ventana de la prueba. |
| Interfaces desde Windows | [Verificación por SSH](27-interfaces-windows.txt) y [manual de acceso](../infra/README.md#abrir-las-interfaces-desde-windows) | Las páginas de Superset, MinIO, HDFS, YARN, Trino y Spark respondieron desde Windows. |
| Recuperación de VM1 | [Verificación posterior al reinicio](28-recuperacion-vm1.txt) | HDFS, YARN, Trino y Superset recuperaron el acceso. YARN registró las tres VM y Spark retomó el punto de control del microlote 1. |
| Reinicios de VM3 | [Diagnóstico de Ubuntu y estado del clúster](29-diagnostico-vm3.txt) | Ubuntu registró bloqueos de CPU de hasta 139 segundos. Los registros del invitado permiten confirmar los bloqueos. Identificar su origen requiere revisar los registros del anfitrión de VirtualBox. |
| Clúster para la defensa | [Estado de las tres VM y sus servicios](30-cluster-defensa.txt) | Tres DataNodes, tres NodeManagers y tres nodos Trino activos. Kafka reportó las tres réplicas sincronizadas en cada partición. |
| Tableros finales para decisiones | [Verificación en el navegador](31-superset-tableros.txt). Capturas de [matrícula](capturas/31-superset-matricula.png), [rendimiento](capturas/31-superset-rendimiento.png), [asistencia](capturas/31-superset-asistencia.png) y [retención](capturas/31-superset-retencion.png) | Se comprobaron dos KPI, tres gráficos y cinco respuestas HTTP 200 por tablero. Cada uno muestra su propósito y la tabla Gold de origen. |
| Ensayo con los tableros finales | [Microlote 2 y consultas de Trino](32-streaming-defensa-final.txt) y [captura en Spark](capturas/32-spark-streaming.png) | Con las cuatro pestañas abiertas, Kafka confirmó 10 mensajes nuevos. Spark conservó 8 eventos únicos y actualizó los indicadores de la hora en Gold. |

### Interfaces y actividad por VM

El 29 de noviembre se abrieron desde Windows las interfaces de los tres DataNodes, los tres NodeManagers y las identidades de Trino. El archivo de prueba HDFS tenía una réplica en cada VM y Trino reportó tareas en los dos workers. [Registro de verificación](33-verificacion-por-vm.txt) · [NodeManager de VM1](capturas/33-vm1-nodemanager.png) · [NodeManager de VM2](capturas/33-vm2-nodemanager.png) · [NodeManager de VM3](capturas/33-vm3-nodemanager.png)

El 30 de noviembre de 2026, las capturas de la defensa y la consulta por el túnel de Windows mostraron las tres máquinas en ejecución en YARN. HDFS informó 17 bloques en VM1 (10.77.36.11), 3 en VM2 (10.77.36.12) y 3 en VM3 (10.77.36.13). [Nodos en YARN](capturas/34-yarn-nodos-defensa.png) · [DataNodes en HDFS](capturas/34-hdfs-nodos-defensa.png)

## Revisión de los entregables del 30 de noviembre

El [informe de verificación](../docs/VERIFICACION_ENTREGA.md) reúne las pruebas actuales de servicios, capas, recursos, SQL y dashboards. El [índice de la entrega](../README.md) localiza los trece requisitos en Windows y Ubuntu. Los registros nuevos llevan el prefijo `35-entrega-`. La aplicación YARN `application_1796074249483_0001` terminó SUCCEEDED y Structured Streaming reanudó el checkpoint y procesó 40 mensajes pendientes.

## Actualización de la guía de demostración del 1 de diciembre

La [guía completa](../GUIA_DEMOSTRACION_COMPLETA.md) incorpora la generación permanente, comandos para cada VM, el túnel de las interfaces, seguimiento Bronze → Silver → Gold y el dashboard en vivo. Se validaron la sintaxis de 31 bloques Bash y cuatro PowerShell, seis enlaces locales y 19 rutas de ejecución en VM1. Se actualizaron las copias del proyecto y de entrega en Ubuntu. Esta comprobación documental no ejecutó los bloques de generación ni reinició servicios. [Registro y huella del documento](39-guia-demostracion-actualizada.txt)

## Manual y repositorio completados el 1 de diciembre

El [manual de instalación](../GUIA_INSTALACION_PASO_A_PASO.md) incorpora requisitos, distribución de los archivos nuevos, arranque Compose del flujo continuo, quinto dashboard, recuperación, persistencia y entrega pública. El [mapa del repositorio](../docs/ESTRUCTURA_DEL_REPOSITORIO.md) organiza los archivos y sus rutas Ubuntu.

Se inicializó Git local en la rama main y se añadieron exclusiones de secretos y archivos de ejecución. El [verificador](../scripts/verificar_repositorio.py) comprueba 50 rutas requeridas, diez consultas e integridad del [inventario](../docs/INVENTARIO_REPOSITORIO.csv). Las pruebas detectaron modificaciones, archivos ausentes y una ruta privada de prueba registrada en Git. Se validó la sintaxis de 37 bloques Bash y 11 PowerShell. [Registro de la revisión](40-manual-y-repositorio.json) · [Desglose Bash](40-manual-bash-validado.json)

## Preparación de la publicación en GitHub del 1 de diciembre

El usuario indicó [kzapanacabrera/big_data_proyecto](https://github.com/kzapanacabrera/big_data_proyecto) como destino. Se configuró el remoto origin para la rama main y se preparó la entrega pública con su inventario. La consulta inicial al remoto no encontró ramas. Se revisaron archivos y paquetes locales para excluir credenciales de la publicación. [Registro de preparación](41-preparacion-github.json)

## Rendimiento observado

La [prueba continua del 1 de diciembre](../GUIA_STREAMING_CONTINUO.md) añade un productor permanente, una tabla Gold por minuto y un tablero que se actualiza automáticamente. [Registro de las tres rondas](38-actualizacion-superset.json) · [Captura final](capturas/38-superset-en-vivo-3.png) · [Conteos de las capas](38-flujo-continuo.txt) · [Observación desde VM2](38-consumo-vm2.txt) · [Observación desde VM3](38-consumo-vm3.txt)

Spark por lotes tardó **2 min 43 s** entre el inicio de la aplicación y la detención de su contexto. Structured Streaming tardó **3 min 48 s** y procesó 341.487 mensajes en un microlote. Los conteos incluyen los mensajes repetidos por el reintento de publicación. El resultado Silver conservó los 199.368 identificadores únicos.

En la medición de recursos del 28 de noviembre de 2026, VM1 tenía 5,0 GiB de disco libre y VM3 disponía de 265 MiB de RAM en ese instante, con 1.023 MiB de memoria de intercambio en uso. Son mediciones puntuales del entorno de demostración. [Registro de recursos](22-recursos.txt)

El ETL distribuido leyó 61.109.684 bytes de HDFS. YARN registró **7 min 14 s** de ejecución, incluida la preparación de los ejecutores. En una medición durante la publicación Silver, el contenedor del driver usaba 759,9 MiB y el NodeManager de VM1 usaba 1,266 GiB. VM1 tenía 4.068 MiB de disco disponible en ese instante. [Registro de YARN](25-etl-academico-yarn.txt)
