"""Repositorio SQLite de trabajos y eventos operativos (`trabajos`, `eventos_trabajo`)."""

from __future__ import annotations

import json

from .migraciones import ahora

_COLS_TRABAJO = (
    "id",
    "tipo",
    "estado",
    "carril",
    "padre_id",
    "opciones_json",
    "creado",
    "iniciado",
    "terminado",
    "error",
    "corrida_id",
    "analisis_id",
)


def _a_dict_trabajo(fila) -> dict:
    dato = dict(zip(_COLS_TRABAJO, fila))
    dato["opciones"] = json.loads(dato.pop("opciones_json"))
    return dato


def crear_trabajo(
    base,
    trabajo_id: str,
    tipo: str,
    carril: str,
    opciones: dict,
    *,
    padre_id: str | None = None,
    corrida_id: int | None = None,
    analisis_id: int | None = None,
) -> dict:
    momento = ahora()
    opciones_json = json.dumps(opciones, ensure_ascii=False)
    with base:
        base.execute(
            "INSERT INTO trabajos (id, tipo, estado, carril, padre_id, opciones_json, creado, corrida_id, analisis_id) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (trabajo_id, tipo, "en_cola", carril, padre_id, opciones_json, momento, corrida_id, analisis_id),
        )
    return leer_trabajo(base, trabajo_id)  # type: ignore[return-value]


def actualizar_trabajo(
    base,
    trabajo_id: str,
    *,
    estado: str | None = None,
    iniciado: str | None = None,
    terminado: str | None = None,
    error: str | None = None,
    corrida_id: int | None = None,
    analisis_id: int | None = None,
) -> None:
    if all(x is None for x in (estado, iniciado, terminado, error, corrida_id, analisis_id)):
        return
    with base:
        base.execute(
            "UPDATE trabajos SET "
            "estado=COALESCE(?, estado), "
            "iniciado=COALESCE(?, iniciado), "
            "terminado=COALESCE(?, terminado), "
            "error=COALESCE(?, error), "
            "corrida_id=COALESCE(?, corrida_id), "
            "analisis_id=COALESCE(?, analisis_id) "
            "WHERE id=?",
            (estado, iniciado, terminado, error, corrida_id, analisis_id, trabajo_id),
        )


def leer_trabajo(base, trabajo_id: str) -> dict | None:
    fila = base.execute(
        "SELECT id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado, error, "
        "corrida_id, analisis_id FROM trabajos WHERE id=?",
        (trabajo_id,),
    ).fetchone()
    return _a_dict_trabajo(fila) if fila else None


def trabajo_activo_en_carril(base, carril: str) -> dict | None:
    fila = base.execute(
        "SELECT id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado, error, "
        "corrida_id, analisis_id FROM trabajos WHERE carril=? AND estado IN ('en_cola','corriendo') "
        "ORDER BY creado DESC LIMIT 1",
        (carril,),
    ).fetchone()
    return _a_dict_trabajo(fila) if fila else None


def listar_trabajos(base, limite: int = 50) -> list[dict]:
    filas = base.execute(
        "SELECT id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado, error, "
        "corrida_id, analisis_id FROM trabajos ORDER BY creado DESC, rowid DESC LIMIT ?",
        (limite,),
    ).fetchall()
    return [_a_dict_trabajo(f) for f in filas]


def agregar_evento(
    base,
    trabajo_id: str,
    orden: int,
    tipo: str,
    paso: str,
    datos: dict,
    momento: str | None = None,
) -> dict:
    ts = momento or ahora()
    datos_json = json.dumps(datos, ensure_ascii=False)
    with base:
        base.execute(
            "INSERT INTO eventos_trabajo (trabajo_id, orden, momento, tipo, paso, datos_json) VALUES (?,?,?,?,?,?)",
            (trabajo_id, orden, ts, tipo, paso, datos_json),
        )
    return {
        "trabajo_id": trabajo_id,
        "orden": orden,
        "momento": ts,
        "tipo": tipo,
        "paso": paso,
        "datos": datos,
    }


def listar_eventos(base, trabajo_id: str, despues_de_orden: int = 0) -> list[dict]:
    filas = base.execute(
        "SELECT trabajo_id, orden, momento, tipo, paso, datos_json FROM eventos_trabajo "
        "WHERE trabajo_id=? AND orden>? ORDER BY orden",
        (trabajo_id, despues_de_orden),
    ).fetchall()
    return [
        {
            "trabajo_id": f[0],
            "orden": f[1],
            "momento": f[2],
            "tipo": f[3],
            "paso": f[4],
            "datos": json.loads(f[5]),
        }
        for f in filas
    ]


def interrumpir_corriendo(base) -> int:
    """Al arrancar el servidor, pasa trabajos en `en_cola`/`corriendo` a `interrumpido`."""
    momento = ahora()
    with base:
        cur = base.execute(
            "UPDATE trabajos SET estado='interrumpido', terminado=?, error=? WHERE estado IN ('en_cola','corriendo')",
            (momento, "El programa se cerró mientras este trabajo seguía en curso."),
        )
    return cur.rowcount


def podar_eventos(base, conservar_por_tipo: int = 50) -> int:
    """Mantiene en `eventos_trabajo` los últimos `conservar_por_tipo` trabajos de cada tipo (`16` D-11)."""
    tipos = [f[0] for f in base.execute("SELECT DISTINCT tipo FROM trabajos").fetchall()]
    mantener: set[str] = set()
    for tipo in tipos:
        ids = base.execute(
            "SELECT id FROM trabajos WHERE tipo=? ORDER BY creado DESC, rowid DESC LIMIT ?",
            (tipo, conservar_por_tipo),
        ).fetchall()
        mantener.update(r[0] for r in ids)
    if not mantener:
        return 0
    todos = [r[0] for r in base.execute("SELECT DISTINCT trabajo_id FROM eventos_trabajo").fetchall()]
    borrar = [(tid,) for tid in todos if tid not in mantener]
    if not borrar:
        return 0
    with base:
        cur = base.executemany("DELETE FROM eventos_trabajo WHERE trabajo_id=?", borrar)
    return cur.rowcount
