# Organización del repositorio del sistema académico

Actualizado el **1 de diciembre de 2026**. Este documento localiza los archivos del proyecto, distingue las fuentes de los datos de ejecución y explica cómo verificar y trasladar la entrega.

## 1. Entradas principales

| Necesidad | Archivo |
| --- | --- |
| Índice de los trece entregables | [README.md](../README.md) |
| Instalar desde cero y desplegar | [Manual de instalación](../GUIA_INSTALACION_PASO_A_PASO.md) |
| Demostrar lo que hace cada VM | [Guía completa de demostración](../GUIA_DEMOSTRACION_COMPLETA.md) |
| Operar el flujo permanente | [Guía de streaming continuo](../GUIA_STREAMING_CONTINUO.md) |
| Ver requisitos y rúbrica | [Guía académica](../GUIA_BIGDATA.md) y [PDF original](../proyecto%20Bigdata.pdf) |
| Revisar estado y pruebas | [Informe del 30 de noviembre](VERIFICACION_ENTREGA.md) e [índice de evidencias](../evidencias/README.md) |
| Continuar el trabajo con otra IA | [Contexto](../CONTEXTO_PARA_OTRA_IA.md) y [memoria](../AGENTS.md) |
| Comprobar integridad de archivos | [Verificador](../scripts/verificar_repositorio.py) e [inventario SHA-256](INVENTARIO_REPOSITORIO.csv) |

## 2. Estructura y criterio de organización

```text
big_data_proy/
├── README.md                         Índice general de entrega
├── .gitignore                        Exclusión de claves y archivos de ejecución
├── .gitattributes                    Tratamiento de texto y archivos binarios
├── .git/                             Control Git local, rama main
├── AGENTS.md y .agents/               Memoria e instrucciones del proyecto
├── CONTEXTO_PARA_OTRA_IA.md            Continuidad del trabajo
├── GUIA_BIGDATA.md                    Requisitos académicos
├── GUIA_INSTALACION_PASO_A_PASO.md     Instalación, despliegue y recuperación
├── GUIA_DEMOSTRACION_COMPLETA.md      Secuencia de defensa por VM
├── GUIA_STREAMING_CONTINUO.md         Operación del productor y tablero en vivo
├── GUIA_DEFENSA_POR_VM.md             Guía anterior de defensa y evidencias
├── proyecto Bigdata.pdf              Consigna original
├── Informe_del_sistema_academico_Big_Data.docx
├── infra/
│   ├── README.md                     Arquitectura, diagramas y puertos
│   ├── compose.vm1.yml               Diez servicios principales de VM1
│   ├── compose.vm2.yml               Cuatro servicios de VM2
│   ├── compose.vm3.yml               Cuatro servicios de VM3
│   ├── compose.en-vivo.yml           Generador y lector adicionales de VM1
│   ├── servicios-comunes.yml         Servicios compartidos por Compose
│   ├── nodos/                        IP, ID Kafka y recursos de cada VM
│   ├── *.sh                          Instalación, red, arranque y verificación
│   ├── *.Dockerfile                  Imágenes de servicios y clientes
│   └── hadoop/, hive/, trino/, superset/, spark/
├── academico/
│   ├── README.md                     Modelo, reglas e indicadores
│   ├── generar.py y verificar.py     Fuente Faker reproducible
│   ├── generar_continuo.py           Faker y publicación Kafka permanente
│   ├── kafka_eventos.py              Publicación por archivo y consumidor Python
│   ├── eventos_defensa.py            Lote identificable para pruebas
│   ├── spark_lotes.py                ETL por archivos sobre YARN
│   ├── spark_streaming.py            Validación, deduplicación y ventanas
│   ├── consultas.sql                 Diez consultas analíticas documentadas
│   ├── trino_consultar.py            Cliente SQL por HTTP
│   ├── dashboards.py                Cuatro tableros históricos
│   ├── dashboard_en_vivo.py          Cuatro KPI y tres gráficos en vivo
│   ├── requirements*.txt             Dependencias Python fijadas
│   └── superset/                     Exportación histórica y código del flujo
├── datos/
│   ├── bronze/                       Fuentes sintéticas y manifiesto
│   └── muestras-lakehouse/            Muestras Parquet y metadatos Iceberg
├── docs/
│   ├── ESTRUCTURA_DEL_REPOSITORIO.md  Este mapa
│   ├── INVENTARIO_REPOSITORIO.csv     Rutas, tamaños y SHA-256
│   ├── VERIFICACION_ENTREGA.md        Informe de la revisión del 30 de noviembre
│   └── configuracion-observada/       Copias históricas de diferencias observadas
├── scripts/
│   └── verificar_repositorio.py       Comprobación local e inventario
└── evidencias/
    ├── README.md                     Índice de pruebas con fecha y procedencia
    ├── 01-... a 40-...                Registros de las etapas realizadas
    └── capturas/                     Imágenes para documentar y defender
```

Las guías permanecen en la raíz para conservar los enlaces existentes. Las configuraciones activas proceden de `infra/`. Las copias de `docs/configuracion-observada/` registran el estado encontrado en una revisión anterior.

## 3. Fuentes, archivos privados y datos de ejecución

| Tipo | Ubicación | Tratamiento |
| --- | --- | --- |
| Fuentes públicas | `infra/`, `academico/`, `scripts/` y documentos | Se incluyen en el inventario y en la entrega. |
| Datos académicos sintéticos | `datos/bronze/` | Se conservan junto con su manifiesto para reproducir la carga. |
| Evidencias | `evidencias/` y muestras del Lakehouse | Se conservan con su fecha. Un registro histórico no sustituye una comprobación actual. |
| Secretos de VM1 | `infra/.env` | Se generan en Ubuntu. Se excluyen de Git, del inventario y de la entrega pública. |
| Secretos de workers | `infra/.env.trino` | Se transfieren a la cuenta correspondiente con permisos privados y se excluyen de la entrega. |
| Configuración pública de nodos | `infra/nodos/vm1.env`, `vm2.env` y `vm3.env` | Se conserva: contiene direcciones y recursos, sin contraseñas. |
| Configuración generada | `infra/trino/config/` y `infra/hadoop/cliente/` | Se reconstruye mediante los scripts y se excluye del inventario público. |
| Estado local | `estado/streaming/` y `auditoria/` | Checkpoint y registros de ejecución de Ubuntu, excluidos de Git. |
| Datos de servicios | Volúmenes Docker de HDFS, Kafka, MinIO, PostgreSQL y Superset | Se conservan y se respaldan por separado. |
| Copia documental Ubuntu | `entrega/` de VM1 | Contiene la entrega pública. Se excluye del Git de la carpeta de ejecución para evitar duplicación. |

La configuración Git conserva los datos sintéticos, documentos y evidencias de este proyecto. El mayor archivo fuente de datos es el JSONL de eventos, de aproximadamente 60 MB. Las credenciales y los volúmenes activos requieren un respaldo privado independiente.

## 4. Dónde está en Ubuntu

| VM | Carpeta de ejecución | Contenido principal |
| --- | --- | --- |
| VM1 | `/home/kevin/bigdata-academico` | Servicios principales, aplicaciones, fuentes, generador, lector y checkpoint. |
| VM2 | `/home/logan/bigdata-academico` | Servicios del nodo, cliente Trino y consultas SQL. |
| VM3 | `/home/ubuntu/bigdata-academico` | Servicios del nodo y configuraciones locales. |
| Entrega completa en VM1 | `/home/kevin/bigdata-academico/entrega` | Copia de las fuentes, datos sintéticos, documentos, muestras y evidencias públicas. |

Desde VM1 puedes mostrar la entrega con:

```bash
cd /home/kevin/bigdata-academico/entrega
ls
ls infra
ls academico
ls docs
ls scripts
less docs/ESTRUCTURA_DEL_REPOSITORIO.md
```

Pulsa `q` para salir. Para ejecutar los servicios vuelve a `/home/kevin/bigdata-academico`.

## 5. Verificar el repositorio y su inventario

En Windows, desde la raíz del proyecto:

```powershell
Set-Location -LiteralPath 'C:\Users\KEVIN ZAPANA\Desktop\big_data_proy'
python scripts/verificar_repositorio.py
git status --short --branch
```

En la copia completa de entrega de VM1:

```bash
cd /home/kevin/bigdata-academico/entrega
python3 scripts/verificar_repositorio.py
```

El verificador usa únicamente la biblioteca estándar de Python. Comprueba los archivos esenciales, las diez consultas SQL y la correspondencia de rutas, tamaños y hashes del inventario. Si existe Git, comprueba también que sus archivos registrados no incluyan rutas privadas o temporales. El resultado correcto termina con `"estado": "CORRECTO"`. El campo `git_local` informa si esa copia tiene control Git.

El inventario contiene los archivos públicos del proyecto y excluye el propio CSV, el manifiesto adicional de entrega, Git y los archivos de ejecución. Cuando se cambie deliberadamente el contenido del repositorio, actualízalo **después** de revisar los cambios:

```powershell
python scripts/verificar_repositorio.py --actualizar-inventario
python scripts/verificar_repositorio.py
```

Una diferencia inesperada de hash debe investigarse antes de regenerar el inventario. La comprobación del repositorio no arranca contenedores ni sustituye las pruebas funcionales del clúster.

## 6. Git y transferencia de la entrega

El proyecto utiliza la rama `main` y el remoto `origin` apunta a [kzapanacabrera/big_data_proyecto](https://github.com/kzapanacabrera/big_data_proyecto). Los archivos conservan sus rutas actuales.

Para comprobar la conexión y el historial desde la carpeta del proyecto:

```powershell
git remote -v
git log -5 --oneline
git status --short --branch
```

Para descargar otra copia en un directorio nuevo:

```powershell
git clone https://github.com/kzapanacabrera/big_data_proyecto.git
```

`.gitignore` excluye los archivos privados, claves, caches, checkpoints y registros de ejecución. `.gitattributes` fija LF para scripts y trata Word, PDF, imágenes y Parquet como archivos binarios.

El apartado **Entrega pública e inventario** del [manual de instalación](../GUIA_INSTALACION_PASO_A_PASO.md#16-entrega-pública-e-inventario) explica cómo empaquetar los archivos incluidos en el inventario y copiarlos a Ubuntu. El manifiesto `ARCHIVOS_VERIFICADOS.json` de VM1 registra los hashes de la copia documental instalada.

