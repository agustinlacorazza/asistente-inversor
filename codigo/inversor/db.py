"""Base SQLite. Todo el SQL del proyecto está en este archivo."""
import json
import sqlite3
from datetime import datetime, timezone

from . import comun

ESQUEMA = """
CREATE TABLE IF NOT EXISTS series (
    serie TEXT, fecha TEXT, valor REAL, fuente TEXT, ingestado TEXT, PRIMARY KEY (serie, fecha));
CREATE TABLE IF NOT EXISTS fotos (            -- paneles del día (bonos, letras, fondos, ...)
    nombre TEXT, fecha TEXT, json TEXT, ingestado TEXT, PRIMARY KEY (nombre, fecha));
CREATE TABLE IF NOT EXISTS corridas (
    id INTEGER PRIMARY KEY, fecha TEXT, creado TEXT, estado TEXT, json TEXT, aprobada TEXT);
CREATE TABLE IF NOT EXISTS recomendaciones (
    corrida_id INTEGER, fecha TEXT, ticker TEXT, clase TEXT, peso REAL, precio REAL, moneda TEXT, ccl REAL,
    PRIMARY KEY (corrida_id, ticker));
CREATE TABLE IF NOT EXISTS llamadas_ia (
    corrida_id INTEGER, rol TEXT, respuesta TEXT, tokens_entrada INTEGER, tokens_salida INTEGER, costo_usd REAL);
"""


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def abrir(ruta=None):
    ruta = ruta or comun.DATOS / "inversor.db"
    if ruta != ":memory:":
        ruta.parent.mkdir(parents=True, exist_ok=True)
    base = sqlite3.connect(ruta, timeout=30)
    if ruta != ":memory:":
        base.execute("PRAGMA journal_mode=WAL")  # el panel puede leer mientras se descargan datos
    base.executescript(ESQUEMA)
    return base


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
