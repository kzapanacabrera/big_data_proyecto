"""Publica eventos JSON académicos y verifica su lectura por Kafka."""

import argparse
import json
import time
from pathlib import Path

from confluent_kafka import OFFSET_BEGINNING, Consumer, Producer, TopicPartition


def publicar(servidores, topic, archivo):
    productor = Producer({
        "bootstrap.servers": servidores,
        "enable.idempotence": True,
        "compression.type": "lz4",
        "linger.ms": 10,
        "socket.timeout.ms": 120_000,
        "message.timeout.ms": 300_000,
    })
    confirmados = 0
    errores = []

    def entrega(error, _mensaje):
        nonlocal confirmados
        if error is None:
            confirmados += 1
        elif not errores:
            errores.append(str(error))

    with archivo.open("rb") as fuente:
        for linea in fuente:
            evento = json.loads(linea)
            while True:
                if errores:
                    raise RuntimeError(errores[0])
                try:
                    productor.produce(topic, key=evento["evento_id"], value=linea.rstrip(b"\r\n"), on_delivery=entrega)
                    break
                except BufferError:
                    productor.poll(0.2)
            productor.poll(0)

    pendientes = productor.flush(240)
    if pendientes or errores:
        raise RuntimeError(f"{pendientes} pendientes. Errores: {errores}")
    print(f"{confirmados} eventos confirmados por Kafka en {topic}")


def verificar(servidores, topic, grupo, minimo):
    consumidor = Consumer({
        "bootstrap.servers": servidores, "group.id": grupo,
        "auto.offset.reset": "earliest", "enable.auto.commit": False,
    })
    eventos = set()
    limite = time.monotonic() + 360
    try:
        metadatos = consumidor.list_topics(topic=topic, timeout=30).topics[topic]
        if metadatos.error:
            raise RuntimeError(str(metadatos.error))
        consumidor.assign([
            TopicPartition(topic, particion, OFFSET_BEGINNING)
            for particion in sorted(metadatos.partitions)
        ])
        while len(eventos) < minimo and time.monotonic() < limite:
            for mensaje in consumidor.consume(num_messages=1000, timeout=4):
                if mensaje.error():
                    raise RuntimeError(str(mensaje.error()))
                evento = json.loads(mensaje.value())
                if mensaje.key().decode("utf-8") != evento["evento_id"]:
                    raise ValueError("La clave Kafka no coincide con el evento")
                eventos.add(evento["evento_id"])
    finally:
        consumidor.close()
    if len(eventos) < minimo:
        raise RuntimeError(f"Solo se leyeron {len(eventos)} eventos únicos")
    print(f"{len(eventos)} eventos únicos leídos desde {topic}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servidores", required=True)
    parser.add_argument("--topic", default="academico.eventos")
    acciones = parser.add_subparsers(dest="accion", required=True)
    enviar = acciones.add_parser("publicar")
    enviar.add_argument("archivo", type=Path)
    leer = acciones.add_parser("verificar")
    leer.add_argument("--grupo", required=True)
    leer.add_argument("--minimo", type=int, default=100_000)
    argumentos = parser.parse_args()
    if argumentos.accion == "publicar":
        publicar(argumentos.servidores, argumentos.topic, argumentos.archivo)
    else:
        verificar(argumentos.servidores, argumentos.topic, argumentos.grupo, argumentos.minimo)


if __name__ == "__main__":
    main()
