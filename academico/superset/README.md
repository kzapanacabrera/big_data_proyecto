# Exportación de los dashboards académicos

[dashboards-academicos.zip](dashboards-academicos.zip) es la exportación nativa de los cuatro dashboards publicados en Superset. Se recuperó por la API el 30 de noviembre de 2026, hora de Bolivia.

El ZIP contiene cuatro dashboards, veinte gráficos (ocho KPI y doce gráficos de análisis), cuatro datasets y la conexión a Trino. El [registro actual](../../evidencias/35-entrega-dashboards.json) conserva el resultado de consultar cada elemento con datos actualizados.

Para reproducir los tableros se puede ejecutar [academico/dashboards.py](../dashboards.py) según la guía de instalación. Para importarlos en una instancia compatible de Superset, usa la opción de importar dashboards y selecciona el ZIP. Esa instancia debe poder alcanzar el coordinador Trino `10.77.36.11:8080` y sus tablas `iceberg.gold`.

Los tableros en uso siguen alojados en Superset de VM1. Con el túnel de defensa abierto se accede a [matrícula](http://127.0.0.1:18090/superset/dashboard/academico-matricula/), [rendimiento](http://127.0.0.1:18090/superset/dashboard/academico-rendimiento/), [asistencia](http://127.0.0.1:18090/superset/dashboard/academico-asistencia/) y [retención](http://127.0.0.1:18090/superset/dashboard/academico-retencion/).
