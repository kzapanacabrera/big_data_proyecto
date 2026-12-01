-- 1. Matrícula y carga académica por sede y periodo.
SELECT periodo_id, sede, SUM(estudiantes) AS estudiantes, SUM(inscripciones) AS inscripciones
FROM iceberg.gold.matricula_periodo
GROUP BY periodo_id, sede
ORDER BY periodo_id, estudiantes DESC, sede;

-- 2. Variación de matrícula frente al periodo anterior por carrera.
WITH matricula AS (
    SELECT periodo_id, carrera_id, SUM(estudiantes) AS estudiantes
    FROM iceberg.gold.matricula_periodo
    GROUP BY periodo_id, carrera_id
)
SELECT *, estudiantes - LAG(estudiantes) OVER (PARTITION BY carrera_id ORDER BY periodo_id) AS cambio
FROM matricula
ORDER BY carrera_id, periodo_id;

-- 3. Materias con menor tasa de aprobación dentro de cada periodo y carrera.
WITH ranking AS (
    SELECT *, DENSE_RANK() OVER (PARTITION BY periodo_id, carrera_id ORDER BY tasa_aprobacion) AS puesto
    FROM iceberg.gold.rendimiento_materia
    WHERE evaluados >= 10
)
SELECT periodo_id, carrera_id, materia, evaluados, tasa_aprobacion, puesto
FROM ranking WHERE puesto <= 3
ORDER BY periodo_id, carrera_id, puesto;

-- 4. Materias por encima del promedio ponderado de su carrera y periodo.
WITH referencia AS (
    SELECT periodo_id, carrera_id, SUM(promedio * evaluados) / NULLIF(SUM(evaluados), 0) AS promedio_carrera
    FROM iceberg.gold.rendimiento_materia
    GROUP BY periodo_id, carrera_id
)
SELECT m.periodo_id, m.carrera_id, m.materia, m.promedio, r.promedio_carrera
FROM iceberg.gold.rendimiento_materia m
JOIN referencia r ON m.periodo_id = r.periodo_id AND m.carrera_id = r.carrera_id
WHERE m.promedio > r.promedio_carrera
ORDER BY m.periodo_id, m.carrera_id, m.promedio DESC;

-- 5. Evolución de ausencias y porcentaje de ausencias por sede.
SELECT periodo_id, sede, SUM(ausencias) AS ausencias, SUM(sesiones) AS sesiones,
       CAST(SUM(ausencias) AS DOUBLE) / NULLIF(SUM(sesiones), 0) AS proporcion_ausencias
FROM iceberg.gold.asistencia_periodo
GROUP BY periodo_id, sede
ORDER BY sede, periodo_id;

-- 6. Retención de cohorte hacia el siguiente periodo observado.
SELECT cohorte, periodo_id, periodo_siguiente, SUM(estudiantes_base) AS estudiantes_base,
       SUM(retenidos) AS retenidos,
       CAST(SUM(retenidos) AS DOUBLE) / NULLIF(SUM(estudiantes_base), 0) AS tasa_retencion
FROM iceberg.gold.retencion_cohorte
GROUP BY cohorte, periodo_id, periodo_siguiente
ORDER BY cohorte, periodo_id;

-- 7. Distribución de estudiantes por nivel de riesgo y carrera.
SELECT periodo_id, carrera_id, riesgo, COUNT(*) AS estudiantes,
       CAST(COUNT(*) AS DOUBLE) / SUM(COUNT(*)) OVER (PARTITION BY periodo_id, carrera_id) AS proporcion
FROM iceberg.gold.riesgo_estudiantil
GROUP BY periodo_id, carrera_id, riesgo
ORDER BY periodo_id, carrera_id, riesgo;

-- 8. Estudiantes de riesgo alto en el periodo más reciente.
SELECT estudiante_id, periodo_id, sede, carrera_id, promedio, tasa_asistencia
FROM iceberg.gold.riesgo_estudiantil
WHERE riesgo = 'alto' AND periodo_id = (SELECT MAX(periodo_id) FROM iceberg.gold.riesgo_estudiantil)
ORDER BY promedio, tasa_asistencia, estudiante_id;

-- 9. Relación entre asistencia y promedio por periodo y banda de asistencia.
WITH bandas AS (
    SELECT periodo_id, promedio,
           CASE WHEN tasa_asistencia >= 0.9 THEN '90 a 100 %'
                WHEN tasa_asistencia >= 0.8 THEN '80 a 89 %'
                WHEN tasa_asistencia >= 0.7 THEN '70 a 79 %'
                ELSE 'menor de 70 %' END AS banda
    FROM iceberg.gold.riesgo_estudiantil
    WHERE tasa_asistencia IS NOT NULL AND promedio IS NOT NULL
)
SELECT periodo_id, banda, COUNT(*) AS estudiantes, AVG(promedio) AS promedio
FROM bandas GROUP BY periodo_id, banda
ORDER BY periodo_id, promedio DESC;

-- 10. Indicadores de Kafka por día a partir de las ventanas horarias de Spark.
SELECT CAST(inicio AS DATE) AS fecha, tipo, SUM(eventos) AS eventos, SUM(ausencias) AS ausencias,
       SUM(promedio_nota * eventos) / NULLIF(SUM(eventos), 0) AS promedio_nota
FROM iceberg.gold.indicadores_ventana
GROUP BY CAST(inicio AS DATE), tipo
ORDER BY fecha, tipo;
