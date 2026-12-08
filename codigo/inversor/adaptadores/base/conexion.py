"""Apertura, WAL y aplicación de migraciones de la base SQLite."""

import sqlite3
import time

from inversor.nucleo import rutas

from .migraciones import MIGRACIONES, ahora, version
from .respaldos import copiar


def abrir(ruta=None):
    ruta = ruta or rutas.DATOS / "inversor.db"
    if ruta != ":memory:":
        ruta.parent.mkdir(parents=True, exist_ok=True)
    base = sqlite3.connect(ruta, timeout=30)
    if ruta != ":memory:":
        _activar_wal(base)
    _migrar(base, ruta)
    return base


def _activar_wal(base, espera=30):
    """WAL deja leer al panel mientras se descargan datos."""
    limite = time.monotonic() + espera
    while True:
        try:
            base.execute("PRAGMA journal_mode=WAL")
            return
        except sqlite3.OperationalError as e:
            if "locked" not in str(e) or time.monotonic() > limite:
                raise
            time.sleep(0.05)


def _migrar(base, ruta):
    base.execute("CREATE TABLE IF NOT EXISTS version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    if version(base) >= MIGRACIONES[-1][0]:
        return
    base.execute("BEGIN IMMEDIATE")
    try:
        actual = version(base)
        con_datos = base.execute("SELECT 1 FROM sqlite_master WHERE name='corridas'").fetchone()
        if actual < MIGRACIONES[-1][0] and con_datos and ruta != ":memory:":
            lectura = sqlite3.connect(ruta, timeout=30)
            try:
                copiar(lectura, ruta.parent / "copias", "antes-de-migrar")
            finally:
                lectura.close()
        for numero, sentencias in MIGRACIONES:
            if numero > actual:
                for sentencia in sentencias:
                    base.execute(sentencia)
                base.execute("INSERT INTO version_esquema VALUES (?,?)", (numero, ahora()))
        base.commit()
    except BaseException:
        base.rollback()
        raise
