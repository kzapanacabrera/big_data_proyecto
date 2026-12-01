"""Genera y publica eventos académicos actuales hasta recibir una señal de parada."""

import argparse
import csv
import json
import signal
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from confluent_kafka import Producer
from faker import Faker


def ejecutar(servidores, topic, inscripciones, intervalo, duplicar_cada):
    with inscripciones.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    if not filas:
        raise ValueError("Se necesitan inscripciones académicas para generar eventos")
    periodo = max(fila["periodo_id"] for fila in filas)
    actuales = [fila for fila in filas if fila["periodo_id"] == periodo]
    faker = Faker("es_MX")
    detener = threading.Event()
    for nombre in (signal.SIGTERM, signal.SIGINT):
        signal.signal(nombre, lambda *_: detener.set())
    productor = Producer({
        "bootstrap.servers": servidores,
        "enable.idempotence": True,
        "acks": "all",
        "compression.type": "lz4",
        "linger.ms": 10,
        "socket.timeout.ms": 120000,
        "delivery.timeout.ms": 300000,
    })
    sesion = "LIVE-" + uuid4().hex[:12]
    confirmados = 0
    generados = 0
    errores = []

    def entregado(error, _mensaje):
        nonlocal confirmados
        if error:
            errores.append(str(error))
        else:
            confirmados += 1

    def enviar(evento):
        datos = json.dumps(evento, ensure_ascii=False).encode("utf-8")
        while True:
            try:
                productor.produce(
                    topic, key=evento["evento_id"], value=datos, on_delivery=entregado,
                )
                break
            except BufferError:
                productor.poll(0.2)
        productor.poll(0)

    def informar():
        print(json.dumps({
            "sesion": sesion, "utc": datetime.now(timezone.utc).isoformat(),
            "eventos_generados": generados, "mensajes_confirmados": confirmados,
            "mensajes_pendientes": len(productor), "topic": topic,
        }), flush=True)

    print(f"GENERADOR_ACTIVO {sesion} topic={topic} intervalo={intervalo}s", flush=True)
    proximo_informe = time.monotonic() + 10
    try:
        while not detener.is_set():
            fila = faker.random_element(actuales)
            generados += 1
            evento = {
                **{k: fila[k] for k in (
                    "inscripcion_id", "estudiante_id", "materia_id", "periodo_id",
                )},
                "evento_id": f"{sesion}-{generados:012d}",
                "fecha_evento": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "numero_sesion": None, "estado_asistencia": None,
                "evaluacion": None, "calificacion": None,
            }
            if faker.random_int(1, 10) <= 7:
                evento.update(
                    tipo="asistencia", numero_sesion=faker.random_int(25, 120),
                    estado_asistencia=faker.random_element(
                        ["presente"] * 15 + ["tarde"] * 2 + ["ausente"] * 3,
                    ),
                )
            else:
                evento.update(
                    tipo="calificacion", evaluacion="seguimiento_continuo",
                    calificacion=max(0, min(100, round(faker.random.gauss(70, 16)))),
                )
            enviar(evento)
            if duplicar_cada and generados % duplicar_cada == 0:
                enviar(evento)
            if time.monotonic() >= proximo_informe:
                if errores:
                    raise RuntimeError(f"Kafka no confirmó la entrega: {errores[:1]}")
                informar()
                proximo_informe = time.monotonic() + 10
            detener.wait(intervalo)
    finally:
        pendientes = productor.flush(40)
        informar()
        if pendientes or errores:
            raise RuntimeError(f"Mensajes pendientes: {pendientes}. Errores: {errores[:1]}")
        print(f"GENERADOR_DETENIDO {sesion}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servidores", required=True)
    parser.add_argument("--topic", default="academico.eventos")
    parser.add_argument("--inscripciones", type=Path, required=True)
    parser.add_argument("--intervalo", type=float, default=0.5)
    parser.add_argument("--duplicar-cada", type=int, default=20)
    args = parser.parse_args()
    if args.intervalo <= 0 or args.duplicar_cada < 0:
        parser.error("El intervalo debe ser positivo y duplicar-cada debe ser cero o positivo")
    ejecutar(args.servidores, args.topic, args.inscripciones, args.intervalo, args.duplicar_cada)
