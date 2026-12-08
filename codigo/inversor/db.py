"""Base SQLite. Todo el SQL del proyecto está en este archivo."""
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from . import comun

# Cada migración se aplica una sola vez, en orden. Nunca borrar tablas, columnas ni datos:
# para cambiar el esquema se agrega una migración nueva al final.
MIGRACIONES = [
    (1, [  # versión 0.1.0; "IF NOT EXISTS" porque esas bases no registraban versión
        """CREATE TABLE IF NOT EXISTS series (
            serie TEXT, fecha TEXT, valor REAL, fuente TEXT, ingestado TEXT, PRIMARY KEY (serie, fecha))""",
        """CREATE TABLE IF NOT EXISTS fotos (            -- paneles del día (bonos, letras, fondos, ...)
            nombre TEXT, fecha TEXT, json TEXT, ingestado TEXT, PRIMARY KEY (nombre, fecha))""",
        """CREATE TABLE IF NOT EXISTS corridas (
            id INTEGER PRIMARY KEY, fecha TEXT, creado TEXT, estado TEXT, json TEXT, aprobada TEXT)""",
        """CREATE TABLE IF NOT EXISTS recomendaciones (
            corrida_id INTEGER, fecha TEXT, ticker TEXT, clase TEXT, peso REAL, precio REAL, moneda TEXT,
            ccl REAL, PRIMARY KEY (corrida_id, ticker))""",
        """CREATE TABLE IF NOT EXISTS llamadas_ia (
            corrida_id INTEGER, rol TEXT, respuesta TEXT, tokens_entrada INTEGER, tokens_salida INTEGER,
            costo_usd REAL)""",
    ]),
    (2, [  # versión 2: lo que carga el usuario y lo que se registra del broker
        "CREATE TABLE aportes (id INTEGER PRIMARY KEY, mes TEXT, monto_ars REAL, creado TEXT)",
        "CREATE TABLE perfiles (id INTEGER PRIMARY KEY, creado TEXT, json TEXT)",
        "CREATE TABLE tiempos (corrida_id INTEGER, paso TEXT, segundos REAL)",
        """CREATE TABLE tenencias (id INTEGER PRIMARY KEY, fecha TEXT, broker TEXT, ticker TEXT, tipo TEXT,
            cantidad REAL, moneda TEXT, origen TEXT, creado TEXT)""",
        "CREATE TABLE mapa_instrumentos (ticker TEXT PRIMARY KEY, clase TEXT, ticker_universo TEXT)",
        """CREATE TABLE operaciones (id INTEGER PRIMARY KEY, fecha TEXT, broker TEXT, ticker TEXT,
            operacion TEXT, cantidad REAL, precio REAL, moneda TEXT, comision REAL, origen TEXT,
            corrida_id INTEGER, creado TEXT)""",
        """CREATE TABLE ordenes (id INTEGER PRIMARY KEY, creado TEXT, entorno TEXT, corrida_id INTEGER,
            ticker TEXT, cantidad REAL, precio REAL, monto REAL, external_id TEXT, presupuesto_json TEXT,
            respuesta_json TEXT, estado TEXT, actualizado TEXT)""",
        """CREATE TABLE verificaciones (id INTEGER PRIMARY KEY, fecha TEXT, ticker TEXT, fuente TEXT,
            resultado TEXT, detalle_json TEXT, creado TEXT)""",
    ]),
]


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def abrir(ruta=None):
    ruta = ruta or comun.DATOS / "inversor.db"
    if ruta != ":memory:":
        ruta.parent.mkdir(parents=True, exist_ok=True)
    base = sqlite3.connect(ruta, timeout=30)
    if ruta != ":memory:":
        _activar_wal(base)
    _migrar(base, ruta)
    return base


def _activar_wal(base, espera=30):
    """WAL deja leer al panel mientras se descargan datos. Cambiar de modo pide la base en exclusiva y
    SQLite ahí no espera solo (ignora `timeout`), así que se reintenta."""
    limite = time.monotonic() + espera
    while True:
        try:
            base.execute("PRAGMA journal_mode=WAL")
            return
        except sqlite3.OperationalError as e:
            if "locked" not in str(e) or time.monotonic() > limite:
                raise
            time.sleep(0.05)


def version(base):
    return base.execute("SELECT COALESCE(MAX(version), 0) FROM version_esquema").fetchone()[0]


def _migrar(base, ruta):
    base.execute("CREATE TABLE IF NOT EXISTS version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    if version(base) >= MIGRACIONES[-1][0]:
        return
    base.execute("BEGIN IMMEDIATE")  # si dos abren a la vez, migra uno solo
    try:
        actual = version(base)
        con_datos = base.execute("SELECT 1 FROM sqlite_master WHERE name='corridas'").fetchone()
        if actual < MIGRACIONES[-1][0] and con_datos and ruta != ":memory:":
            lectura = sqlite3.connect(ruta, timeout=30)  # ve el estado anterior a la migración
            try:
                _copiar(lectura, ruta.parent / "copias", "antes-de-migrar")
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


def respaldar(base, conservar=12):
    """Copia la base a `copias/`, junto a ella, y deja las últimas `conservar`. None si está en memoria."""
    archivo = base.execute("PRAGMA database_list").fetchone()[2]
    if not archivo:
        return None
    carpeta = Path(archivo).parent / "copias"
    destino = _copiar(base, carpeta, "inversor")
    for vieja in sorted(carpeta.glob("inversor-*.db"))[:-conservar]:
        vieja.unlink()
    return destino


def _copiar(base, carpeta, prefijo):
    """Copia consistente de la base (API de respaldo de SQLite). Devuelve la ruta."""
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"{prefijo}-{datetime.now(comun.BUENOS_AIRES):%Y%m%d-%H%M%S-%f}.db"
    provisoria = destino.with_suffix(".tmp")
    copia = sqlite3.connect(provisoria)
    try:
        base.backup(copia)
    finally:
        copia.close()
    provisoria.replace(destino)  # nunca queda una copia a medias con nombre de copia buena
    return destino


def guardar_serie(base, serie, puntos, fuente, reemplazar=True):
    """`reemplazar`: las series ajustadas (Yahoo) cambian hacia atrás y se reescriben enteras."""
    momento = ahora()
    with base:  # borrar y volver a escribir queda en una sola transacción corta
        if reemplazar:
            base.execute("DELETE FROM series WHERE serie=?", (serie,))
        base.executemany("INSERT OR REPLACE INTO series VALUES (?,?,?,?,?)",
                         [(serie, d.isoformat(), v, fuente, momento) for d, v in puntos])


def leer_serie(base, serie, hasta=None):
    sql = "SELECT fecha, valor FROM series WHERE serie=?"
    args = [serie]
    if hasta:
        sql += " AND fecha<=?"
        args.append(hasta.isoformat())
    return [(comun.a_fecha(f), v) for f, v in base.execute(sql + " ORDER BY fecha", args)]


def guardar_foto(base, nombre, datos):
    with base:
        base.execute("INSERT OR REPLACE INTO fotos VALUES (?,?,?,?)",
                     (nombre, comun.hoy().isoformat(), json.dumps(datos, ensure_ascii=False), ahora()))


def leer_foto(base, nombre):
    """(datos, fecha) de la foto más reciente, o (None, None)."""
    fila = base.execute("SELECT json, fecha FROM fotos WHERE nombre=? ORDER BY fecha DESC LIMIT 1",
                        (nombre,)).fetchone()
    return (json.loads(fila[0]), fila[1]) if fila else (None, None)


def fotos_anteriores(base, nombre, antes_de):
    for (texto,) in base.execute("SELECT json FROM fotos WHERE nombre=? AND fecha<?", (nombre, antes_de)):
        yield json.loads(texto)


def ultimas_fotos(base, nombre, cuantas):
    """Las fotos más recientes primero."""
    return [json.loads(texto) for (texto,) in base.execute(
        "SELECT json FROM fotos WHERE nombre=? ORDER BY fecha DESC LIMIT ?", (nombre, cuantas))]


def guardar_corrida(base, estado, filas):
    """`filas`: [(ticker, clase, peso 0..1, precio, moneda, ccl)]. Nunca pisa corridas anteriores."""
    cursor = base.execute("INSERT INTO corridas (fecha, creado, estado, json) VALUES (?,?,?,?)",
                          (estado["fecha"], ahora(), estado["estado"], "{}"))
    corrida = cursor.lastrowid
    estado["corrida"] = corrida
    base.execute("UPDATE corridas SET json=? WHERE id=?", (json.dumps(estado, ensure_ascii=False), corrida))
    base.executemany("INSERT INTO recomendaciones VALUES (?,?,?,?,?,?,?,?)",
                     [(corrida, estado["fecha"], *f) for f in filas])
    base.commit()
    return corrida


def ultima_corrida(base):
    fila = base.execute("SELECT json, aprobada FROM corridas ORDER BY id DESC LIMIT 1").fetchone()
    if not fila:
        return None
    estado = json.loads(fila[0])
    estado["aprobada"] = fila[1]
    return estado


def aprobar(base, corrida):
    cambiadas = base.execute("UPDATE corridas SET aprobada=? WHERE id=?", (ahora(), corrida)).rowcount
    base.commit()
    return cambiadas == 1


def recomendaciones_por_mes(base, antes_de=None):
    """Última corrida de cada mes: {mes: [dict]}; opcionalmente solo meses anteriores a `antes_de`."""
    ids = base.execute("SELECT substr(fecha,1,7), MAX(id) FROM corridas GROUP BY 1 ORDER BY 1").fetchall()
    salida = {}
    for mes, corrida in ids:
        if antes_de and mes >= antes_de:
            continue
        salida[mes] = [dict(zip(("fecha", "ticker", "clase", "peso", "precio", "moneda", "ccl"), f))
                       for f in base.execute("SELECT fecha, ticker, clase, peso, precio, moneda, ccl "
                                             "FROM recomendaciones WHERE corrida_id=?", (corrida,))]
    return salida


def guardar_llamada_ia(base, corrida, rol, respuesta, entrada, salida, costo):
    base.execute("INSERT INTO llamadas_ia VALUES (?,?,?,?,?,?)",
                 (corrida, rol, json.dumps(respuesta, ensure_ascii=False), entrada, salida, costo))
    base.commit()
