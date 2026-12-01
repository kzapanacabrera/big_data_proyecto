"""Genera matrículas, notas y eventos sintéticos de una universidad ficticia."""

import argparse
import csv
import json
import random
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

PERIODOS = [
    ("2025-1", datetime(2025, 2, 10, tzinfo=timezone.utc)),
    ("2025-2", datetime(2025, 8, 4, tzinfo=timezone.utc)),
    ("2026-1", datetime(2026, 2, 9, tzinfo=timezone.utc)),
    ("2026-2", datetime(2026, 8, 3, tzinfo=timezone.utc)),
]
SEDES = ("La Paz", "El Alto", "Cochabamba", "Santa Cruz", "Sucre")
PLANES = {
    "SIS": (
        "Programación I", "Matemática Discreta", "Álgebra", "Comunicación Académica",
        "Programación II", "Estructuras de Datos", "Cálculo I", "Arquitectura de Computadores",
        "Bases de Datos", "Estadística Aplicada", "Redes I", "Análisis de Sistemas",
        "Ingeniería de Software", "Sistemas Distribuidos", "Redes II", "Minería de Datos",
    ),
    "ADM": (
        "Administración I", "Matemática Financiera I", "Contabilidad I", "Comunicación Empresarial",
        "Administración II", "Matemática Financiera II", "Contabilidad II", "Microeconomía",
        "Finanzas I", "Costos", "Estadística Empresarial", "Mercadotecnia I",
        "Finanzas II", "Gestión del Talento", "Investigación de Mercados", "Operaciones",
    ),
    "IND": (
        "Introducción a Ingeniería", "Cálculo I", "Física I", "Dibujo Técnico",
        "Cálculo II", "Física II", "Materiales", "Probabilidad",
        "Procesos Industriales", "Estadística Industrial", "Termodinámica", "Logística",
        "Control de Calidad", "Gestión de Operaciones", "Investigación Operativa", "Seguridad Industrial",
    ),
}


def escribir_csv(destino, nombre, campos, filas):
    with (destino / nombre).open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(filas)


def instante(fecha):
    return fecha.isoformat(timespec="seconds")


def generar(destino, cantidad, semilla):
    destino.mkdir(parents=True, exist_ok=True)
    if any(destino.iterdir()):
        raise ValueError(f"El directorio de salida debe estar vacío: {destino}")

    azar = random.Random(semilla)
    faker = Faker("es_MX")
    faker.seed_instance(semilla)
    estudiantes = []
    perfiles = {}
    planes = {}
    materias = []
    for programa, titulos in PLANES.items():
        planes[programa] = []
        for ordinal, titulo in enumerate(titulos, 1):
            materia_id = f"{programa}{ordinal:03d}"
            planes[programa].append(materia_id)
            materias.append({
                "materia_id": materia_id, "materia": titulo, "carrera_id": programa,
                "nivel": (ordinal - 1) // 4 + 1, "creditos": azar.randint(3, 6),
            })

    for numero in range(1, cantidad + 1):
        estudiante_id = f"E{numero:05d}"
        cohorte = azar.choices(range(len(PERIODOS)), weights=(43, 24, 19, 14))[0]
        carrera = azar.choice(tuple(PLANES))
        estudiantes.append({
            "estudiante_id": estudiante_id, "nombre": faker.first_name(),
            "apellidos": faker.last_name() + " " + faker.last_name(),
            "sede": azar.choices(SEDES, weights=(31, 26, 20, 16, 7))[0],
            "carrera_id": carrera, "cohorte": PERIODOS[cohorte][0],
        })
        perfiles[estudiante_id] = {
            "cohorte": cohorte, "nivel": 0, "activo": True,
            "asistencia": azar.betavariate(12, 2), "rendimiento": azar.gauss(69, 12),
        }

    inscripciones = []
    calificaciones = []
    conteos = Counter()
    periodos = [
        {"periodo_id": periodo, "inicio": inicio.date(), "fin": (inicio + timedelta(weeks=15)).date()}
        for periodo, inicio in PERIODOS
    ]
    with (destino / "eventos.jsonl").open("w", encoding="utf-8") as flujo:
        for indice_periodo, (periodo, inicio) in enumerate(PERIODOS):
            eventos = []
            for estudiante in estudiantes:
                estudiante_id = estudiante["estudiante_id"]
                perfil = perfiles[estudiante_id]
                if not perfil["activo"] or indice_periodo < perfil["cohorte"]:
                    continue
                nivel = perfil["nivel"]
                materias_del_periodo = planes[estudiante["carrera_id"]][nivel * 4 : nivel * 4 + 4]
                notas_periodo = []
                for materia_id in materias_del_periodo:
                    inscripcion_id = f"{estudiante_id}-{periodo}-{materia_id}"
                    inscripciones.append({
                        "inscripcion_id": inscripcion_id, "estudiante_id": estudiante_id,
                        "materia_id": materia_id, "periodo_id": periodo,
                        "fecha_inscripcion": (inicio - timedelta(days=azar.randint(2, 17))).date(),
                    })
                    base_evento = {
                        "inscripcion_id": inscripcion_id, "estudiante_id": estudiante_id,
                        "materia_id": materia_id, "periodo_id": periodo,
                    }
                    presencias = 0.0
                    for sesion in range(24):
                        fecha = inicio + timedelta(weeks=sesion // 2, days=3 * (sesion % 2), hours=13)
                        asistencia = azar.choices(
                            ("presente", "tarde", "ausente"),
                            weights=(perfil["asistencia"] * 0.95, perfil["asistencia"] * 0.05, 1 - perfil["asistencia"]),
                        )[0]
                        presencias += {"presente": 1.0, "tarde": 0.5, "ausente": 0.0}[asistencia]
                        eventos.append({
                            **base_evento, "evento_id": f"A-{inscripcion_id}-{sesion + 1:02d}",
                            "tipo": "asistencia", "fecha_evento": instante(fecha),
                            "numero_sesion": sesion + 1, "estado_asistencia": asistencia,
                            "evaluacion": None, "calificacion": None,
                        })

                    notas = []
                    for evaluacion, semana in (("parcial_1", 5), ("parcial_2", 9), ("final", 13)):
                        nota = max(0, min(100, round(azar.gauss(perfil["rendimiento"] + (presencias / 24 - 0.8) * 25, 9))))
                        notas.append(nota)
                        eventos.append({
                            **base_evento, "evento_id": f"C-{inscripcion_id}-{evaluacion}",
                            "tipo": "calificacion", "fecha_evento": instante(inicio + timedelta(weeks=semana, days=4, hours=18)),
                            "numero_sesion": None, "estado_asistencia": None,
                            "evaluacion": evaluacion, "calificacion": nota,
                        })
                    final = round(notas[0] * 0.30 + notas[1] * 0.30 + notas[2] * 0.40, 1)
                    notas_periodo.append(final)
                    calificaciones.append({"inscripcion_id": inscripcion_id, "nota_final": final, "aprobada": int(final >= 51)})

                perfil["nivel"] += 1
                rendimiento = sum(notas_periodo) / len(notas_periodo)
                perfil["activo"] = azar.random() >= (0.27 if rendimiento < 55 else 0.09)

            eventos.sort(key=lambda evento: (evento["fecha_evento"], evento["evento_id"]))
            for evento in eventos:
                flujo.write(json.dumps(evento, ensure_ascii=False, separators=(",", ":")) + "\n")
                conteos[evento["tipo"]] += 1

    escribir_csv(destino, "estudiantes.csv", ("estudiante_id", "nombre", "apellidos", "sede", "carrera_id", "cohorte"), estudiantes)
    escribir_csv(destino, "materias.csv", ("materia_id", "materia", "carrera_id", "nivel", "creditos"), materias)
    escribir_csv(destino, "periodos.csv", ("periodo_id", "inicio", "fin"), periodos)
    escribir_csv(destino, "inscripciones.csv", ("inscripcion_id", "estudiante_id", "materia_id", "periodo_id", "fecha_inscripcion"), inscripciones)
    escribir_csv(destino, "calificaciones.csv", ("inscripcion_id", "nota_final", "aprobada"), calificaciones)
    resumen = {
        "origen": "Universidad ficticia, datos sintéticos generados con Faker",
        "locale_faker": "es_MX", "semilla": semilla, "estudiantes": len(estudiantes),
        "materias": len(materias), "periodos": len(periodos), "inscripciones": len(inscripciones),
        "calificaciones_finales": len(calificaciones), "eventos_total": sum(conteos.values()),
        "eventos_por_tipo": dict(conteos),
    }
    texto = json.dumps(resumen, ensure_ascii=False, indent=2)
    (destino / "manifiesto.json").write_text(texto + "\n", encoding="utf-8")
    print(texto)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destino", type=Path, required=True)
    parser.add_argument("--estudiantes", type=int, default=720)
    parser.add_argument("--semilla", type=int, default=20261128)
    args = parser.parse_args()
    if args.estudiantes < 1:
        parser.error("--estudiantes debe ser mayor que cero")
    try:
        generar(args.destino, args.estudiantes, args.semilla)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
