---
name: proyecto-bigdata
description: Planifica, implementa, verifica o documenta el proyecto académico Big Data de este espacio. Úsala para su clúster de tres VM, su flujo Medallion de Kafka y Spark a Iceberg, Trino y Superset, o su entrega y defensa.
---

# Proyecto Big Data

Lee [AGENTS.md](../../../AGENTS.md) para identificar las máquinas, sus roles y el último estado de SSH. Consulta [GUIA_BIGDATA.md](../../../GUIA_BIGDATA.md) para los requisitos, las pruebas de aceptación y la rúbrica. Usa el [enunciado original](../../../proyecto%20Bigdata.pdf) para resolver dudas sobre la consigna.

## Según la tarea

- **Infraestructura.** Antes de instalar servicios, aplica la preparación indicada en AGENTS.md y en la guía. Crea una carpeta del proyecto por VM, registra y detén los contenedores activos conservando sus datos, y resuelve los conflictos de puertos en las tres máquinas. Despliega con un Compose por VM y comprueba los puertos y las direcciones anunciadas desde los clientes. Para validar el clúster, comprueba los tres DataNodes, los tres NodeManagers, los tres brokers KRaft y los dos Trino Workers. Usa el inventario para elegir el destino de cada operación y registra los cambios confirmados.
- **Datos y procesamiento.** Usa el generador reproducible con Faker en `academico/generar.py`. Mantén consistentes las inscripciones, materias, notas y eventos de asistencia del sistema académico. Demuestra la trazabilidad desde Bronze hasta Gold con una aplicación Spark en YARN, las transformaciones Silver y al menos 100.000 eventos sintéticos procesados con Structured Streaming, incluyendo deduplicación y resultados por ventanas.
- **Analítica y entrega.** Consulta desde Trino los datasets Iceberg de Gold con Hive Metastore y MinIO. Verifica los mínimos de cinco datasets Gold, diez consultas documentadas y cuatro dashboards de Superset conectados a Trino. Revisa la cobertura completa de la rúbrica y distingue en el informe las comprobaciones realizadas de las pendientes. Vincula las evidencias al nodo, aplicación, tabla o dashboard que las produjo.

Guarda en `evidencias/` las salidas y capturas de los pasos importantes. Identifica si muestran la ejecución directamente o una vista de un registro recuperado. Los archivos de entrega y pruebas deben quedar libres de credenciales. Usa la guía para elegir las comprobaciones de cada tarea.
