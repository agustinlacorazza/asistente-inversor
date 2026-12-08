"""Copias de seguridad consistentes y atómicas de SQLite."""

import sqlite3
from datetime import datetime
from pathlib import Path

from inversor.nucleo.fechas import BUENOS_AIRES


def copiar(base, carpeta, prefijo):
    """Copia consistente de la base (API de respaldo de SQLite). Devuelve la ruta."""
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"{prefijo}-{datetime.now(BUENOS_AIRES):%Y%m%d-%H%M%S-%f}.db"
    provisoria = destino.with_suffix(".tmp")
    copia = sqlite3.connect(provisoria)
    try:
        base.backup(copia)
    finally:
        copia.close()
    provisoria.replace(destino)
    return destino


def respaldar(base, conservar=12):
    """Copia la base a `copias/`, junto a ella, y deja las últimas `conservar`. None si está en memoria."""
    archivo = base.execute("PRAGMA database_list").fetchone()[2]
    if not archivo:
        return None
    carpeta = Path(archivo).parent / "copias"
    destino = copiar(base, carpeta, "inversor")
    for vieja in sorted(carpeta.glob("inversor-*.db"))[:-conservar]:
        vieja.unlink()
    return destino
