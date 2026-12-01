"""Crea y comprueba cuatro dashboards del sistema académico en Superset."""

import json
import os
from dataclasses import dataclass
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

@dataclass(frozen=True)
class Metrica:
    nombre: str
    sql: str
    formato: str = ",.0f"


@dataclass(frozen=True)
class Grafico:
    titulo: str
    metrica: Metrica
    dimension: str = "periodo_id"
    limite: int = 100
    ascendente: bool = False


@dataclass(frozen=True)
class Panel:
    slug: str
    titulo: str
    uso: str
    tabla: str
    indicadores: tuple[Metrica, Metrica]
    graficos: tuple[Grafico, Grafico, Grafico]


INSCRIPCIONES = Metrica("Inscripciones", "sum(inscripciones)")
SEDES = Metrica("Sedes con matrícula", "count(DISTINCT sede)")
PROMEDIO = Metrica("Nota media sobre 100", "sum(promedio * evaluados) / nullif(sum(evaluados), 0)", ".1f")
APROBACION = Metrica("Tasa de aprobación", "sum(tasa_aprobacion * evaluados) / nullif(sum(evaluados), 0)", ".1%")
AUSENCIAS = Metrica("Ausencias", "sum(ausencias)")
AUSENTISMO = Metrica("Tasa de ausentismo", "cast(sum(ausencias) AS double) / nullif(sum(sesiones), 0)", ".1%")
RETENIDOS = Metrica("Continuaciones observadas", "sum(retenidos)")
RETENCION = Metrica("Tasa de retención", "cast(sum(retenidos) AS double) / nullif(sum(estudiantes_base), 0)", ".1%")

PANELES = (
    Panel(
        "matricula", "Matrícula académica",
        "Planifica cupos y carga docente comparando la demanda por semestre, sede y carrera.",
        "matricula_periodo", (INSCRIPCIONES, SEDES),
        (Grafico("Evolución de las inscripciones", INSCRIPCIONES),
         Grafico("Inscripciones por sede", INSCRIPCIONES, "sede"),
         Grafico("Inscripciones por carrera", INSCRIPCIONES, "carrera_id")),
    ),
    Panel(
        "rendimiento", "Rendimiento académico",
        "Prioriza el apoyo docente según la evolución de las notas, las diferencias entre carreras "
        "y las materias con menor aprobación. Las tasas se ponderan por evaluados.",
        "rendimiento_materia", (PROMEDIO, APROBACION),
        (Grafico("Evolución de la nota media", PROMEDIO),
         Grafico("Aprobación por carrera", APROBACION, "carrera_id"),
         Grafico("Ocho materias con menor aprobación", APROBACION, "materia", limite=8, ascendente=True)),
    ),
    Panel(
        "asistencia", "Asistencia académica",
        "Prioriza el seguimiento de estudiantes según los periodos, sedes y carreras con mayor ausentismo. "
        "La tasa divide las ausencias entre las sesiones registradas.",
        "asistencia_periodo", (AUSENCIAS, AUSENTISMO),
        (Grafico("Evolución del ausentismo", AUSENTISMO),
         Grafico("Ausentismo por sede", AUSENTISMO, "sede"),
         Grafico("Ausentismo por carrera", AUSENTISMO, "carrera_id")),
    ),
    Panel(
        "retencion", "Retención académica",
        "Identifica dónde reforzar la reinscripción según las diferencias entre semestres, cohortes y sedes. "
        "La retención se calcula entre semestres observados consecutivos.",
        "retencion_cohorte", (RETENIDOS, RETENCION),
        (Grafico("Retención al siguiente semestre", RETENCION),
         Grafico("Retención por cohorte de ingreso", RETENCION, "cohorte"),
         Grafico("Retención por sede", RETENCION, "sede")),
    ),
)


class Superset:
    def __init__(self, direccion, usuario, clave):
        self.direccion = direccion.rstrip("/")
        self.cliente = build_opener(HTTPCookieProcessor(CookieJar()))
        self.headers = {"Content-Type": "application/json", "Referer": self.direccion + "/"}
        login = self.llamar("POST", "security/login", {
            "username": usuario, "password": clave, "provider": "db", "refresh": False,
        })
        self.headers["Authorization"] = "Bearer " + login["access_token"]
        self.headers["X-CSRFToken"] = self.llamar("GET", "security/csrf_token/")["result"]

    def llamar(self, metodo, recurso, contenido=None):
        datos = json.dumps(contenido).encode("utf-8") if contenido is not None else None
        solicitud = Request(f"{self.direccion}/api/v1/{recurso}", data=datos, headers=self.headers, method=metodo)
        try:
            with self.cliente.open(solicitud, timeout=90) as respuesta:
                return json.load(respuesta)
        except HTTPError as error:
            raise RuntimeError(f"{metodo} {recurso}: HTTP {error.code}: {error.read(600).decode()}") from None

    def buscar(self, recurso, criterio):
        pagina = 0
        while True:
            resultado = self.llamar("GET", f"{recurso}/?q=(page:{pagina},page_size:100)")
            for entidad in resultado["result"]:
                if criterio(entidad):
                    return entidad["id"]
            pagina += 1
            if pagina * 100 >= resultado["count"]:
                return None

    def asegurar(self, recurso, criterio, atributos, actualizar=False):
        entidad_id = self.buscar(recurso, criterio)
        if entidad_id is None:
            return self.llamar("POST", f"{recurso}/", atributos)["id"]
        if actualizar:
            self.llamar("PUT", f"{recurso}/{entidad_id}", atributos)
        return entidad_id


def posicion(panel, elementos):
    layout = {
        "DASHBOARD_VERSION_KEY": "v2",
        "ROOT_ID": {"id": "ROOT_ID", "type": "ROOT", "children": ["GRID_ID"]},
        "GRID_ID": {"id": "GRID_ID", "type": "GRID", "children": [], "parents": ["ROOT_ID"]},
        "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": panel.titulo}},
    }
    descripcion = (
        f"{panel.uso}\n\n"
        f"**Fuente** `iceberg.gold.{panel.tabla}` · **KPI** acumulados del historial disponible."
    )
    secciones = (
        ("descripcion", [("MARKDOWN-proposito", "MARKDOWN", {"code": descripcion})], 12, 13),
        ("indicadores", elementos[:2], 6, 22),
        ("evolucion", elementos[2:3], 12, 39),
        ("comparaciones", elementos[3:], 6, 45),
    )
    for nombre, celdas, ancho, alto in secciones:
        fila = "ROW-" + nombre
        padres = ["ROOT_ID", "GRID_ID"]
        layout["GRID_ID"]["children"].append(fila)
        layout[fila] = {
            "id": fila, "type": "ROW", "parents": padres,
            "children": [clave for clave, _, _ in celdas],
            "meta": {"background": "BACKGROUND_TRANSPARENT"},
        }
        for clave, tipo, meta in celdas:
            layout[clave] = {
                "id": clave, "type": tipo, "children": [], "parents": [*padres, fila],
                "meta": {**meta, "width": ancho, "height": alto},
            }
    return layout


def preparar_grafico(dataset_id, metrica, definicion=None, subheader="Historial disponible"):
    medida = {
        "expressionType": "SQL", "sqlExpression": metrica.sql,
        "label": metrica.nombre, "optionName": "metric_academico",
    }
    formulario = {
        "datasource": f"{dataset_id}__table", "time_range": "No filter",
        "y_axis_format": metrica.formato, "color_scheme": "supersetColors",
    }
    consulta_base = {"time_range": "No filter", "metrics": [medida], "is_timeseries": False}
    if definicion is None:
        formulario.update(viz_type="big_number_total", metric=medida, subheader=subheader)
        consulta_base["columns"] = []
    else:
        es_periodo = definicion.dimension == "periodo_id"
        es_cohorte = definicion.dimension == "cohorte"
        es_cronologico = es_periodo or es_cohorte
        orden = definicion.dimension if es_cronologico else medida
        formulario.update(
            viz_type="echarts_timeseries_line" if es_periodo else "echarts_timeseries_bar",
            x_axis=definicion.dimension, metrics=[medida], groupby=[], row_limit=definicion.limite,
            show_legend=False,
            x_axis_sort=definicion.dimension if es_cronologico else metrica.nombre,
            x_axis_sort_asc=es_cronologico or definicion.ascendente,
            order_desc=not (es_cronologico or definicion.ascendente),
            zoomable=False, show_value=True, marker_enabled=es_periodo,
        )
        if definicion.dimension == "materia":
            formulario.update(orientation="horizontal")
        consulta_base.update(
            columns=[definicion.dimension], row_limit=definicion.limite,
            orderby=[[orden, es_cronologico or definicion.ascendente]],
        )
    consulta = {
        "datasource": {"id": dataset_id, "type": "table"}, "force": False, "form_data": formulario,
        "queries": [consulta_base], "result_format": "json", "result_type": "full",
    }
    return formulario, consulta


def crear(panel, api, database_id):
    slug = "academico-" + panel.slug
    dataset_id = api.asegurar("dataset", lambda item: item["table_name"] == panel.tabla, {
        "database": database_id, "schema": "gold", "table_name": panel.tabla,
    })
    dashboard_id = api.asegurar("dashboard", lambda item: item["slug"] == slug, {
        "dashboard_title": panel.titulo, "slug": slug, "published": False,
    })
    configuraciones = [
        (f"{panel.titulo} · {metrica.nombre}", *preparar_grafico(dataset_id, metrica))
        for metrica in panel.indicadores
    ]
    configuraciones.extend(
        (grafico.titulo, *preparar_grafico(dataset_id, grafico.metrica, grafico))
        for grafico in panel.graficos
    )
    for titulo, _, consulta in configuraciones:
        datos = api.llamar("POST", "chart/data", consulta)["result"][0]
        if not datos.get("data"):
            raise RuntimeError(f"{titulo} todavía no devuelve datos de Trino")
        print(f"  {titulo} | {len(datos['data'])} filas", flush=True)

    elementos = []
    for titulo, formulario, consulta in configuraciones:
        grafico_id = api.asegurar("chart", lambda item: item["slice_name"] == titulo, {
            "slice_name": titulo, "description": f"{panel.uso} Fuente: iceberg.gold.{panel.tabla}.",
            "viz_type": formulario["viz_type"], "datasource_id": dataset_id, "datasource_type": "table",
            "dashboards": [dashboard_id], "params": json.dumps(formulario), "query_context": json.dumps(consulta),
        }, actualizar=True)
        visible = titulo.removeprefix(panel.titulo + " · ")
        elementos.append((f"CHART-{grafico_id}", "CHART", {
            "chartId": grafico_id, "sliceName": titulo, "sliceNameOverride": visible,
        }))
    api.llamar("PUT", f"dashboard/{dashboard_id}", {
        "dashboard_title": panel.titulo, "slug": slug, "published": True,
        "position_json": json.dumps(posicion(panel, elementos)),
    })
    anterior = api.buscar("chart", lambda item: item["slice_name"] == panel.titulo)
    if anterior is not None:
        recurso = f"chart/{anterior}"
        asociados = [d["id"] for d in api.llamar("GET", recurso)["result"]["dashboards"]]
        if dashboard_id in asociados:
            api.llamar("PUT", recurso, {"dashboards": [d for d in asociados if d != dashboard_id]})
    print(f"{panel.titulo} | 2 KPI | 3 gráficos | /superset/dashboard/{slug}/", flush=True)


if __name__ == "__main__":
    api = Superset(os.environ.get("SUPERSET_URL", "http://127.0.0.1:8090"), "academico", os.environ["SUPERSET_PASSWORD"])
    database_id = api.asegurar("database", lambda item: item["database_name"] == "Trino académico", {
        "database_name": "Trino académico", "sqlalchemy_uri": "trino://academico@10.77.36.11:8080/iceberg/gold",
    })
    for panel in PANELES:
        crear(panel, api, database_id)
