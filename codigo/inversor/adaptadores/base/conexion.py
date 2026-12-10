"""Apertura, WAL y aplicación de migraciones de la base SQLite."""

import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorEsquemaFuturo

from . import observatorio_repo
from .migraciones import MIGRACIONES, ahora, version
from .respaldos import copiar


def _verificar_no_futuro(base):
    existe = base.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='version_esquema'").fetchone()
    if not existe:
        return
    actual = version(base)
    soportada = MIGRACIONES[-1][0]
    if actual > soportada:
        raise ErrorEsquemaFuturo(actual, soportada)


def abrir(ruta=None):
    ruta = ruta or rutas.DATOS / "inversor.db"
    if ruta != ":memory:":
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
    base = sqlite3.connect(ruta, timeout=30)
    try:
        _verificar_no_futuro(base)
        base.execute("PRAGMA foreign_keys=ON")
        if ruta != ":memory:":
            _activar_wal(base)
            base.execute("PRAGMA synchronous=NORMAL")
            base.execute("PRAGMA temp_store=MEMORY")
        _migrar(base, ruta)
        return base
    except BaseException:
        base.close()
        raise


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
    base.execute("PRAGMA foreign_keys=OFF")
    try:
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
                    if numero == 4 and ruta != ":memory:":
                        _migrar_cache_archivos(base, Path(ruta).parent / "cache")
                    if numero == 16:
                        observatorio_repo.migrar_senales_desde_tesis(base)
                    base.execute("INSERT INTO version_esquema VALUES (?,?)", (numero, ahora()))
            base.commit()
        except BaseException:
            base.rollback()
            raise
    finally:
        base.execute("PRAGMA foreign_keys=ON")


def _migrar_cache_archivos(base, carpeta_cache: Path):
    """Migra `cache/*.json` heredados a `respuestas_fuente` sin borrar los archivos."""
    if not carpeta_cache.is_dir():
        return
    for archivo in sorted(carpeta_cache.glob("*.json")):
        try:
            datos = archivo.read_bytes()
            mtime = datetime.fromtimestamp(archivo.stat().st_mtime, tz=timezone.utc).isoformat(timespec="seconds")
        except OSError:
            continue
        base.execute(
            "INSERT OR IGNORE INTO respuestas_fuente "
            "(clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo, bytes) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (archivo.stem, "cache_legada", "", mtime, 200, None, None, datos, len(datos)),
        )
