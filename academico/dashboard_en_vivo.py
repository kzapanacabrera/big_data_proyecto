"""Publica un tablero de Superset con las medidas de los últimos quince minutos."""

import json
import os

from dashboards import Grafico, Metrica, Panel, Superset, posicion, preparar_grafico

EVENTOS = Metrica("Eventos en 15 minutos", "sum(eventos)")
AUSENTISMO = Metrica(
    "Ausentismo en vivo",
    "cast(sum(ausencias) AS double) / nullif(sum(CASE WHEN tipo='asistencia' "
    "THEN eventos ELSE 0 END), 0)", ".1%",
)
PROMEDIO = Metrica(
    "Nota media en vivo", "sum(suma_notas) / nullif(sum(notas_validas), 0)", ".1f",
)
APROBACION = Metrica(
    "Aprobación en vivo", "cast(sum(aprobadas) AS double) / nullif(sum(notas_validas), 0)",
    ".1%",
)


def publicar():
    api = Superset(
        os.environ.get("SUPERSET_URL", "http://127.0.0.1:8090"),
        "academico", os.environ["SUPERSET_PASSWORD"],
    )
    database_id = api.buscar("database", lambda d: d["database_name"] == "Trino académico")
    if database_id is None:
        raise RuntimeError("Primero debe existir la conexión Trino académico en Superset")
    sql = (
        "SELECT * FROM iceberg.gold.actividad_minuto "
        "WHERE inicio >= CAST(current_timestamp AT TIME ZONE 'UTC' AS timestamp) "
        "- INTERVAL '15' MINUTE"
    )
    dataset_id = api.buscar(
        "dataset", lambda d: d["table_name"] == "actividad_minuto_en_vivo",
    )
    if dataset_id is None:
        dataset_id = api.llamar("POST", "dataset/", {
            "database": database_id, "schema": "gold",
            "table_name": "actividad_minuto_en_vivo", "sql": sql,
        })["id"]
    api.llamar("PUT", f"dataset/{dataset_id}", {"sql": sql, "cache_timeout": -1})
    slug = "academico-en-vivo"
    dashboard_id = api.asegurar(
        "dashboard", lambda d: d["slug"] == slug,
        {"dashboard_title": "Actividad académica en vivo", "slug": slug, "published": False},
    )
    panel = Panel(
        "en-vivo", "Actividad académica en vivo",
        "Sigue la asistencia y las calificaciones de los últimos 15 minutos. "
        "El tablero se actualiza cada 30 segundos después de que Spark confirma "
        "cada microlote. La ventana temporal se expresa en UTC.",
        "actividad_minuto", (EVENTOS, AUSENTISMO), (),
    )
    comparaciones = [
        Grafico("Eventos por minuto", EVENTOS, "inicio", ascendente=True),
        Grafico("Ausentismo por sede en vivo", AUSENTISMO, "sede"),
        Grafico("Nota media por carrera en vivo", PROMEDIO, "carrera_id"),
    ]
    configuraciones = [
        (m.nombre, *preparar_grafico(dataset_id, m, subheader="Últimos 15 minutos"))
        for m in (EVENTOS, AUSENTISMO, PROMEDIO, APROBACION)
    ]
    for grafico in comparaciones:
        formulario, consulta = preparar_grafico(dataset_id, grafico.metrica, grafico)
        if grafico.dimension == "inicio":
            formulario.update(
                viz_type="echarts_timeseries_line", x_axis_sort="inicio",
                x_axis_sort_asc=True, order_desc=False, marker_enabled=True,
            )
            consulta["form_data"] = formulario
            consulta["queries"][0]["orderby"] = [["inicio", True]]
        configuraciones.append((grafico.titulo, formulario, consulta))
    elementos = []
    for titulo, formulario, consulta in configuraciones:
        resultado = api.llamar("POST", "chart/data", {**consulta, "force": True})["result"][0]
        if not resultado.get("data"):
            raise RuntimeError(f"Todavía no hay datos para {titulo}. Espera el primer microlote.")
        cid = api.asegurar(
            "chart", lambda c: c["slice_name"] == titulo,
            {
                "slice_name": titulo, "viz_type": formulario["viz_type"],
                "datasource_id": dataset_id, "datasource_type": "table",
                "dashboards": [dashboard_id], "params": json.dumps(formulario),
                "query_context": json.dumps(consulta), "cache_timeout": -1,
                "description": panel.uso + " Fuente iceberg.gold.actividad_minuto.",
            },
            actualizar=True,
        )
        elementos.append((
            f"CHART-{cid}", "CHART",
            {"chartId": cid, "sliceName": titulo, "sliceNameOverride": titulo},
        ))
        print(f"{titulo} | {len(resultado['data'])} filas", flush=True)
    layout = posicion(panel, [*elementos[:2], *elementos[4:]])
    layout["MARKDOWN-proposito"]["meta"]["code"] = (
        panel.uso + "\n\n**Fuente** `iceberg.gold.actividad_minuto` · "
        "**Actualización automática** 30 segundos."
    )
    fila = "ROW-indicadores"
    layout[fila]["children"] = [e[0] for e in elementos[:4]]
    for clave, tipo, meta in elementos[:4]:
        layout[clave] = {
            "id": clave, "type": tipo, "children": [],
            "parents": ["ROOT_ID", "GRID_ID", fila],
            "meta": {**meta, "width": 3, "height": 22},
        }
    actual = api.llamar("GET", f"dashboard/{dashboard_id}")["result"]
    metadata = json.loads(actual.get("json_metadata") or "{}")
    metadata.update(
        refresh_frequency=30, timed_refresh_immune_slices=[], stagger_refresh=False,
    )
    api.llamar("PUT", f"dashboard/{dashboard_id}", {
        "dashboard_title": panel.titulo, "slug": slug, "published": True,
        "position_json": json.dumps(layout), "json_metadata": json.dumps(metadata),
    })
    print(f"TABLERO_EN_VIVO /superset/dashboard/{slug}/", flush=True)


if __name__ == "__main__":
    publicar()
