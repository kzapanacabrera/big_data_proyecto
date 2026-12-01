"""Comprueba la estructura y el inventario público del proyecto, sin usar Docker."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REQUERIDOS = (
    "README.md", "AGENTS.md", "GUIA_BIGDATA.md",
    "GUIA_INSTALACION_PASO_A_PASO.md", "GUIA_DEMOSTRACION_COMPLETA.md",
    "GUIA_STREAMING_CONTINUO.md", "CONTEXTO_PARA_OTRA_IA.md",
    ".gitignore", ".gitattributes", ".agents/skills/proyecto-bigdata/SKILL.md",
    "docs/ESTRUCTURA_DEL_REPOSITORIO.md", "docs/VERIFICACION_ENTREGA.md",
    "infra/compose.vm1.yml", "infra/compose.vm2.yml", "infra/compose.vm3.yml",
    "infra/compose.en-vivo.yml", "infra/servicios-comunes.yml",
    "infra/nodos/vm1.env", "infra/nodos/vm2.env", "infra/nodos/vm3.env",
    "infra/preparar-vm.sh", "infra/instalar-docker.sh", "infra/red-cluster.sh",
    "infra/desplegar-nodo.sh", "infra/verificar-cluster.sh",
    "infra/arrancar-vm1.sh", "infra/arrancar-superset.sh",
    "infra/cargar-bronze.sh", "infra/ejecutar-spark-vm1.sh", "infra/en-vivo.sh",
    "infra/spark/iniciar-streaming.sh", "infra/generador.Dockerfile",
    "academico/generar.py", "academico/verificar.py",
    "academico/generar_continuo.py", "academico/kafka_eventos.py",
    "academico/spark_lotes.py", "academico/spark_streaming.py",
    "academico/dashboards.py", "academico/dashboard_en_vivo.py",
    "academico/trino_consultar.py", "academico/consultas.sql",
    "academico/requirements.txt", "academico/requirements-kafka.txt",
    "datos/bronze/manifiesto.json", "datos/bronze/eventos.jsonl",
    "datos/muestras-lakehouse/procedencia.json", "evidencias/README.md",
    "proyecto Bigdata.pdf", "Informe_del_sistema_academico_Big_Data.docx",
)
OMITIR_DIR = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache",
    "auditoria", "estado", "entrega", "respaldos",
}
INVENTARIO = "docs/INVENTARIO_REPOSITORIO.csv"


def es_publico(rel):
    ruta = Path(rel)
    if any(p in OMITIR_DIR or p.startswith(".tmp") for p in ruta.parts):
        return False
    if rel in (INVENTARIO, "ARCHIVOS_VERIFICADOS.json") or rel.startswith(("infra/trino/config/", "infra/hadoop/cliente/")):
        return False
    nombre = ruta.name
    return not (
        nombre == ".env" or nombre.startswith(".env.")
        or nombre.startswith(("id_rsa", "id_ed25519"))
        or nombre in ("authorized_keys", "known_hosts", "Thumbs.db", ".DS_Store")
        or ruta.suffix.lower() in (".pem", ".key", ".tmp", ".log", ".pyc", ".pyo")
    )


def inventariar(raiz):
    filas = []
    for path in sorted(raiz.rglob("*"), key=lambda p: p.relative_to(raiz).as_posix()):
        rel = path.relative_to(raiz).as_posix()
        if path.is_file() and not path.is_symlink() and es_publico(rel):
            filas.append({
                "ruta": rel,
                "bytes": str(path.stat().st_size),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            })
    return filas


def verificar(raiz, actualizar=False):
    faltantes = [rel for rel in REQUERIDOS if not (raiz / rel).is_file()]
    if faltantes:
        raise ValueError("Faltan archivos requeridos: " + ", ".join(faltantes))
    consultas = [
        bloque for bloque in (raiz / "academico/consultas.sql").read_text(encoding="utf-8").split(";")
        if bloque.strip()
    ]
    if len(consultas) != 10:
        raise ValueError(f"Se esperaban diez consultas, se encontraron {len(consultas)}")
    git_activo = (raiz / ".git").exists()
    if git_activo:
        git = subprocess.run(
            ["git", "-C", str(raiz), "ls-files", "-z"],
            capture_output=True, check=True,
        )
        privados = [
            p for p in git.stdout.decode("utf-8").split("\0")
            if p and not es_publico(p) and p != INVENTARIO
        ]
        if privados:
            raise ValueError("Archivos privados o temporales registrados en Git: " + ", ".join(privados))
    filas = inventariar(raiz)
    destino = raiz / INVENTARIO
    if actualizar:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=["ruta", "bytes", "sha256"], lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(filas)
    if not destino.exists():
        raise ValueError("Falta el inventario. Ejecuta con --actualizar-inventario.")
    with destino.open(encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames != ["ruta", "bytes", "sha256"]:
            raise ValueError("El inventario debe contener ruta, bytes y sha256")
        guardado = list(lector)
    conocidos = {f["ruta"]: f for f in guardado}
    actuales = {f["ruta"]: f for f in filas}
    if len(conocidos) != len(guardado):
        raise ValueError("El inventario contiene rutas duplicadas")
    if conocidos != actuales:
        diferentes = sorted(
            p for p in conocidos.keys() | actuales.keys() if conocidos.get(p) != actuales.get(p)
        )
        raise ValueError("Inventario desactualizado o archivo modificado: " + ", ".join(diferentes))
    return {
        "estado": "CORRECTO", "raiz": str(raiz), "requeridos": len(REQUERIDOS),
        "archivos_publicos": len(filas), "bytes_publicos": sum(int(f["bytes"]) for f in filas),
        "consultas_sql": len(consultas), "git_local": git_activo,
        "inventario": INVENTARIO,
        "alcance": "Estructura e integridad de archivos. Los servicios se verifican con la guía de demostración.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--actualizar-inventario", action="store_true")
    args = parser.parse_args()
    try:
        resultado = verificar(args.raiz.resolve(), args.actualizar_inventario)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(json.dumps({"estado": "ERROR", "detalle": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

