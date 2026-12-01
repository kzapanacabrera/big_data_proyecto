"""Valida la consistencia entre las fuentes CSV y los eventos del sistema académico."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path


def leer_csv(origen, nombre):
    with (origen / nombre).open(newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def exigir(condicion, detalle):
    if not condicion:
        raise ValueError(detalle)


def verificar(origen, minimo_eventos):
    manifiesto = json.loads((origen / "manifiesto.json").read_text(encoding="utf-8"))
    estudiantes = {fila["estudiante_id"]: fila for fila in leer_csv(origen, "estudiantes.csv")}
    materias = {fila["materia_id"]: fila for fila in leer_csv(origen, "materias.csv")}
    periodos = {fila["periodo_id"]: fila for fila in leer_csv(origen, "periodos.csv")}
    inscripciones = {fila["inscripcion_id"]: fila for fila in leer_csv(origen, "inscripciones.csv")}
    finales = {fila["inscripcion_id"]: fila for fila in leer_csv(origen, "calificaciones.csv")}
    exigir(set(finales) == set(inscripciones), "Las notas finales no coinciden con las inscripciones")
    por_periodo = Counter()
    for fila in inscripciones.values():
        estudiante = estudiantes[fila["estudiante_id"]]
        materia = materias[fila["materia_id"]]
        periodo = periodos[fila["periodo_id"]]
        exigir(estudiante["carrera_id"] == materia["carrera_id"], "Materia fuera de la carrera")
        exigir(estudiante["cohorte"] <= periodo["periodo_id"], "Inscripción anterior a la cohorte")
        exigir(date.fromisoformat(fila["fecha_inscripcion"]) < date.fromisoformat(periodo["inicio"]), "Fecha de inscripción inválida")
        por_periodo[periodo["periodo_id"]] += 1

    ids_eventos = set()
    cantidad = Counter()
    asistencia = defaultdict(set)
    notas = defaultdict(dict)
    fecha_anterior = ""
    with (origen / "eventos.jsonl").open(encoding="utf-8") as flujo:
        for linea in flujo:
            evento = json.loads(linea)
            evento_id = evento["evento_id"]
            inscripcion_id = evento["inscripcion_id"]
            inscripcion = inscripciones[inscripcion_id]
            exigir(evento_id not in ids_eventos, f"Evento duplicado: {evento_id}")
            ids_eventos.add(evento_id)
            exigir(all(evento[clave] == inscripcion[clave] for clave in ("estudiante_id", "materia_id", "periodo_id")), f"Evento fuera de inscripción: {evento_id}")
            exigir(fecha_anterior <= evento["fecha_evento"], f"Evento fuera de orden: {evento_id}")
            fecha_anterior = evento["fecha_evento"]
            fecha = datetime.fromisoformat(fecha_anterior)
            periodo = periodos[inscripcion["periodo_id"]]
            exigir(fecha.utcoffset() is not None and periodo["inicio"] <= fecha.date().isoformat() <= periodo["fin"], f"Fecha inválida: {evento_id}")
            tipo = evento["tipo"]
            cantidad[tipo] += 1
            if tipo == "asistencia":
                sesion = evento["numero_sesion"]
                exigir(sesion not in asistencia[inscripcion_id], f"Sesión duplicada: {evento_id}")
                exigir(evento["estado_asistencia"] in {"presente", "tarde", "ausente"}, f"Asistencia inválida: {evento_id}")
                asistencia[inscripcion_id].add(sesion)
            elif tipo == "calificacion":
                evaluacion = evento["evaluacion"]
                exigir(evaluacion not in notas[inscripcion_id], f"Evaluación duplicada: {evento_id}")
                exigir(0 <= evento["calificacion"] <= 100, f"Calificación inválida: {evento_id}")
                notas[inscripcion_id][evaluacion] = evento["calificacion"]
            else:
                raise ValueError(f"Tipo de evento desconocido: {tipo}")

    for inscripcion_id, fila in finales.items():
        exigir(asistencia[inscripcion_id] == set(range(1, 25)), f"Sesiones incompletas: {inscripcion_id}")
        evaluaciones = notas[inscripcion_id]
        exigir(evaluaciones.keys() == {"parcial_1", "parcial_2", "final"}, f"Evaluaciones incompletas: {inscripcion_id}")
        esperado = round(evaluaciones["parcial_1"] * 0.30 + evaluaciones["parcial_2"] * 0.30 + evaluaciones["final"] * 0.40, 1)
        exigir(float(fila["nota_final"]) == esperado and int(fila["aprobada"]) == int(esperado >= 51), f"Nota final inconsistente: {inscripcion_id}")

    metricas = {
        "estudiantes": len(estudiantes), "materias": len(materias), "periodos": len(periodos),
        "inscripciones": len(inscripciones), "calificaciones_finales": len(finales),
        "eventos_total": len(ids_eventos), "eventos_por_tipo": dict(cantidad),
    }
    for clave, valor in metricas.items():
        exigir(manifiesto.get(clave) == valor, f"El manifiesto difiere en {clave}")
    exigir(len(ids_eventos) >= minimo_eventos, f"Faltan eventos para el mínimo de {minimo_eventos}")
    print("VERIFICACIÓN DE DATOS ACADÉMICOS | Faker")
    print(f"Origen: {origen}")
    for clave, valor in metricas.items():
        print(f"{clave}: {valor}")
    print(f"inscripciones_por_periodo: {dict(sorted(por_periodo.items()))}")
    print("Integridad referencial: OK")
    print("Unicidad y orden temporal de los eventos: OK")
    print("Asistencia y cálculo de notas finales: OK")
    print(f"Mínimo de {minimo_eventos} eventos: OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origen", type=Path)
    parser.add_argument("--minimo-eventos", type=int, default=100_000)
    argumentos = parser.parse_args()
    verificar(argumentos.origen, argumentos.minimo_eventos)
