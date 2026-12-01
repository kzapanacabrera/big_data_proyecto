"""Construye un lote identificable de eventos nuevos para la defensa."""

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def generar(inscripciones, salida):
    with inscripciones.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    periodo = max(fila["periodo_id"] for fila in filas)
    elegidas = {}
    for fila in filas:
        if fila["periodo_id"] == periodo:
            elegidas.setdefault(fila["estudiante_id"], fila)
        if len(elegidas) == 4:
            break
    if len(elegidas) != 4:
        raise ValueError("Se necesitan cuatro estudiantes inscritos en el último periodo")

    lote = "DEF-" + uuid4().hex[:12]
    fecha = datetime.now(timezone.utc).replace(microsecond=0)
    eventos = []
    for i, fila in enumerate(elegidas.values(), 1):
        base = {k: fila[k] for k in ("inscripcion_id", "estudiante_id", "materia_id", "periodo_id")}
        base["fecha_evento"] = fecha.isoformat()
        eventos.append({
            **base, "evento_id": f"{lote}-A{i}", "tipo": "asistencia",
            "numero_sesion": 101, "estado_asistencia": "ausente" if i == 1 else "presente",
            "evaluacion": None, "calificacion": None,
        })
        eventos.append({
            **base, "evento_id": f"{lote}-C{i}", "tipo": "calificacion",
            "numero_sesion": None, "estado_asistencia": None,
            "evaluacion": "seguimiento_defensa", "calificacion": 65 + i * 5,
        })
    with salida.open("x", encoding="utf-8") as archivo:
        for evento in [*eventos, eventos[0], eventos[1]]:
            archivo.write(json.dumps(evento, ensure_ascii=False) + "\n")
    print(json.dumps({
        "lote": lote, "enviado_utc": fecha.isoformat(), "mensajes": 10, "eventos_unicos": 8,
        "ventana_utc": fecha.strftime("%Y-%m-%d %H:00:00"),
    }))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inscripciones", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()
    generar(args.inscripciones, args.salida)
