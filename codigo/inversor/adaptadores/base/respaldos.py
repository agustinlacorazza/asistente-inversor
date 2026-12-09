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


def inspeccionar_bd_solo_lectura(ruta_bd: Path) -> tuple[int, str | None]:
    """Devuelve `(cantidad_corridas, ultima_fecha)` abriendo la base en modo solo lectura."""
    if not Path(ruta_bd).is_file():
        return 0, None
    con = sqlite3.connect(f"file:{ruta_bd}?mode=ro", uri=True, timeout=5)
    try:
        existe = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='corridas'").fetchone()
        if not existe:
            return 0, None
        fila = con.execute("SELECT COUNT(*), MAX(fecha) FROM corridas").fetchone()
        if not fila:
            return 0, None
        return int(fila[0] or 0), (str(fila[1]) if fila[1] else None)
    except sqlite3.Error:
        return 0, None
    finally:
        con.close()


def copiar_bd_consistente(origen_bd: Path, destino_bd: Path) -> None:
    """Copia consistente de SQLite sin tocar el origen y verificando `PRAGMA integrity_check`."""
    destino_bd.parent.mkdir(parents=True, exist_ok=True)
    provisoria = destino_bd.with_suffix(".import.tmp")
    src = sqlite3.connect(f"file:{origen_bd}?mode=ro", uri=True, timeout=15)
    dst = sqlite3.connect(provisoria)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    con_check = sqlite3.connect(provisoria, timeout=10)
    try:
        ok = con_check.execute("PRAGMA integrity_check").fetchone()
        if not ok or str(ok[0]).lower() != "ok":
            raise RuntimeError("La copia importada de la base no superó PRAGMA integrity_check.")
    finally:
        con_check.close()
    provisoria.replace(destino_bd)
