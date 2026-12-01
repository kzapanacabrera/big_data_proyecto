"""Ejecuta consultas del proyecto mediante el protocolo HTTP de Trino."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def consultar(servidor, sql):
    cabeceras = {"X-Trino-User": "academico", "X-Trino-Source": "verificacion-bigdata"}
    solicitud = Request(servidor + "/v1/statement", data=sql.encode("utf-8"), headers=cabeceras)
    columnas = []
    filas = []
    while solicitud:
        with urlopen(solicitud, timeout=70) as respuesta:
            pagina = json.load(respuesta)
        if "error" in pagina:
            raise RuntimeError(pagina["error"]["message"])
        if "columns" in pagina:
            columnas = [columna["name"] for columna in pagina["columns"]]
        filas.extend(pagina.get("data", []))
        siguiente = pagina.get("nextUri")
        if siguiente:
            uri = urlsplit(siguiente)
            ruta = uri.path + ("?" + uri.query if uri.query else "")
            solicitud = Request(servidor + ruta, headers=cabeceras)
        else:
            solicitud = None
    return columnas, filas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servidor", default="http://10.77.36.11:8080")
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--archivo", type=Path)
    grupo.add_argument("--sql")
    argumentos = parser.parse_args()
    consultas = [argumentos.sql] if argumentos.sql else [
        bloque.strip() for bloque in argumentos.archivo.read_text(encoding="utf-8").split(";") if bloque.strip()
    ]
    for numero, sql in enumerate(consultas, 1):
        columnas, filas = consultar(argumentos.servidor.rstrip("/"), sql)
        print(f"Consulta {numero} | {len(filas)} filas")
        print(" | ".join(columnas))
        for fila in filas[:5]:
            print(json.dumps(fila, ensure_ascii=False))
    print(f"Consultas ejecutadas: {len(consultas)}")


if __name__ == "__main__":
    main()
