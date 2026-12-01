# Generación continua y tablero académico en vivo

El flujo está desplegado en VM1 mediante los servicios `generador` y `streaming` de Docker Compose. Faker produce aproximadamente dos eventos nuevos por segundo relacionados con inscripciones existentes. Kafka los replica entre las tres VM. Spark valida y deduplica los microlotes, escribe Iceberg en MinIO y actualiza Gold. Trino consulta la nueva tabla y Superset refresca sus siete elementos cada 30 segundos.

## Abrir el tablero

Con el túnel de defensa abierto, entra a [Actividad académica en vivo](http://127.0.0.1:18090/superset/dashboard/academico-en-vivo/). Usa la cuenta `academico`. El tablero tiene cuatro KPI y tres gráficos.

- Eventos de los últimos quince minutos.
- Ausentismo calculado sobre los eventos de asistencia.
- Nota media de las calificaciones recibidas.
- Aprobación calculada con el umbral de la simulación, 51 sobre 100.
- Evolución de eventos por minuto, ausentismo por sede y nota media por carrera.

La ventana es móvil y está expresada en UTC. Una vez transcurridos quince minutos, salen del indicador las observaciones más antiguas mientras entran las nuevas. Los registros completos siguen disponibles en Bronze y Silver.

Si necesitas abrir únicamente Superset y Spark desde Windows, ejecuta en otra ventana de PowerShell el siguiente túnel. Utiliza el túnel de defensa existente cuando ya esté abierto.

```powershell
ssh -N -o ExitOnForwardFailure=yes -p 2222 `
  -L 127.0.0.1:18090:127.0.0.1:8090 `
  -L 127.0.0.1:14040:10.77.36.11:4040 kevin@26.198.56.191
```

## Operar desde Ubuntu de VM1

Entra por SSH y abre la carpeta de ejecución.

```bash
cd /home/kevin/bigdata-academico
bash infra/en-vivo.sh estado
```

Para iniciar o reanudar los servicios, ejecuta lo siguiente.

```bash
bash infra/en-vivo.sh iniciar
```

El productor y el lector tienen política `unless-stopped`. Docker puede recuperarlos después de arrancar la VM. Spark usa el checkpoint existente en `estado/streaming/`. El generador crea un identificador de sesión nuevo cuando arranca.

Para ver las confirmaciones del productor y después los microlotes, utiliza estos comandos. `Ctrl+C` termina la vista del registro.

```bash
docker logs -f --tail 5 bigdata-academico-generador
```

```bash
docker logs --since 10m bigdata-academico-streaming 2>&1 \
  | grep -E 'STREAMING_ACTIVO|MICROLOTE'
```

Para detener la generación, ejecuta lo siguiente. El lector continúa procesando lo que haya quedado pendiente.

```bash
bash infra/en-vivo.sh detener
```

El intervalo inicial es de medio segundo entre eventos. Para configurar un evento nuevo por segundo, puedes recrear el productor con el siguiente comando.

```bash
EVENTO_INTERVALO=1 bash infra/en-vivo.sh iniciar
```

## Mostrar las otras dos máquinas

En una terminal SSH de VM2 observa los eventos a través de su broker.

```bash
cd /home/logan/bigdata-academico
sudo docker exec bigdata-academico-kafka-1 \
  /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server 10.77.36.12:9092 --topic academico.eventos \
  --group "vivo-vm2-$(date +%s)" --max-messages 10 --timeout-ms 60000 \
  --property print.key=true
```

En VM3 puedes observar la partición que lideraba durante la prueba. La metadata de Kafka indica su líder actual.

```bash
cd /home/ubuntu/bigdata-academico
sudo docker exec bigdata-academico-kafka-1 \
  /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server 10.77.36.13:9092 --topic academico.eventos \
  --partition 2 --offset latest --max-messages 10 --timeout-ms 60000 \
  --property print.key=true
```

Los mensajes incluyen `evento_id`, la hora UTC real de generación, el estudiante, la materia, el periodo y la inscripción. Los ID comienzan con `LIVE-` y su sesión. La observación por consola muestra los eventos accesibles desde esos nodos. El ISR del topic verifica las réplicas sincronizadas de los tres brokers.

El flujo continuo utiliza Kafka en las tres VM, Spark en VM1, MinIO, Hive, PostgreSQL, Trino y Superset. HDFS y YARN siguen dando soporte al ETL distribuido por archivos descrito en la [guía completa de demostración](GUIA_DEMOSTRACION_COMPLETA.md).

## Consultar Gold por consola

En VM1 o VM2, desde `~/bigdata-academico`, ejecuta lo siguiente.

```bash
python3 academico/trino_consultar.py --sql \
  "SELECT inicio,tipo,sede,carrera_id,eventos,ausencias,notas_validas
   FROM iceberg.gold.actividad_minuto
   ORDER BY inicio DESC,tipo,sede LIMIT 5"
```

Las capas de recepción y limpieza son `iceberg.bronze.eventos_kafka` e `iceberg.silver.eventos_stream`. El agregado nuevo es `iceberg.gold.actividad_minuto`. Superset utiliza un dataset virtual que selecciona los últimos quince minutos de esa tabla.

Cada veinte eventos nuevos, el productor envía una repetición deliberada. Bronze conserva ese mensaje adicional y Silver lo deduplica por `evento_id`. Los registros de generación distinguen `eventos_generados` de `mensajes_confirmados`.

## Archivos de la implementación

| Archivo | Función |
| --- | --- |
| [generar_continuo.py](academico/generar_continuo.py) | Generación con Faker y publicación Kafka hasta recibir una señal de parada. |
| [spark_streaming.py](academico/spark_streaming.py) | Recepción, validación, deduplicación y agregaciones horarias y por minuto. |
| [dashboard_en_vivo.py](academico/dashboard_en_vivo.py) | Publicación de cuatro KPI, tres gráficos y actualización automática. |
| [compose.en-vivo.yml](infra/compose.en-vivo.yml) | Complemento del Compose de VM1 para los dos servicios continuos. |
| [generador.Dockerfile](infra/generador.Dockerfile) | Imagen Python con Faker y el cliente Kafka fijados por versión. |
| [iniciar-streaming.sh](infra/spark/iniciar-streaming.sh) | Configuración de Spark y arranque con el checkpoint persistente. |
| [en-vivo.sh](infra/en-vivo.sh) | Operación de los servicios y publicación del tablero con la acción `tablero`. |

Los archivos en uso están bajo `/home/kevin/bigdata-academico` en VM1. El tablero está guardado en el volumen de Superset y los datos están en MinIO. El [paquete de código del flujo](academico/superset/flujo-en-vivo-codigo.zip) reúne los programas y las configuraciones públicas para reproducirlo mediante la acción `tablero`.

## Prueba del 1 de diciembre de 2026

En el navegador se observaron **972, 1.029 y 1.087 eventos** durante tres muestras consecutivas, con la página abierta y refresco automático. Cada muestra mostró cuatro KPI y tres gráficos. Las 21 consultas de esas tres rondas devolvieron HTTP 200 y estado `success`. [Resultados de actualización automática](evidencias/38-actualizacion-superset.json) · [Captura final](evidencias/capturas/38-superset-en-vivo-3.png)

Una medición del circuito registró 1.135 mensajes confirmados por el productor, 1.080 ya presentes en Bronze, 1.029 eventos únicos de esa sesión en Silver y 1.029 en la ventana de Gold. La diferencia entre el productor y las capas procesadas corresponde al avance entre etapas durante la medición. Entre Bronze y Silver había 51 mensajes repetidos. [Conteos por capa](evidencias/38-flujo-continuo.txt)

Durante la prueba se observó un timeout de Kafka y Docker recuperó el productor automáticamente. Se ampliaron sus tiempos de tolerancia a las demoras de red y los informes pasaron a mostrar también los mensajes pendientes de confirmación. [Recuperación observada](evidencias/38-recuperacion-productor.txt) · [Ajuste aplicado](evidencias/38-ajuste-productor.txt)

VM2 leyó cinco eventos nuevos y VM3 leyó tres. Durante la comprobación, el topic conservaba tres réplicas sincronizadas por partición. Se observó una demora temporal al conectar por SSH con VM3 y el reintento respondió correctamente. [Consumo VM2](evidencias/38-consumo-vm2.txt) · [Consumo VM3](evidencias/38-consumo-vm3.txt)

Spark procesa en microlotes y Superset consulta periódicamente. La actualización completa ocurre después de que termina el microlote y llega el siguiente refresco del tablero.
