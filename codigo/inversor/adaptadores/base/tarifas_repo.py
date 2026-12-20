"""Lecturas de tarifarios de brokers (append-only: una fila por lectura, nunca se pisa ni se borra).

Todo el SQL de `tarifas_broker` vive acá. La fila guarda el veredicto de la validación al momento de leer; la tarifa que
«se usa hoy» se decide al leer (`dominio/costos/tarifario_motor.elegir_vigente`), porque depende de la fecha.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from typing import Any

from inversor.dominio.costos.tarifa_modelos import TarifaBroker
from inversor.dominio.costos.validar_tarifas import ACEPTADAS, RETENIDAS, Hallazgo

from .migraciones import ahora

_COLS = (
    "id, broker, plan, fecha_lectura, descargado_en, url, hash_fragmento, vigente_desde, orientativo, "
    "estado_extraccion, motivo, tarifas_json, validacion, hallazgos_json, confirma_a, creado"
)


def guardar_lectura(
    conexion: sqlite3.Connection,
    tarifa: TarifaBroker,
    validacion: str,
    hallazgos: Sequence[Hallazgo] = (),
    *,
    confirma_a: int | None = None,
) -> int:
    cur = conexion.execute(
        "INSERT INTO tarifas_broker (broker, plan, fecha_lectura, descargado_en, url, hash_fragmento, vigente_desde, "
        "orientativo, estado_extraccion, motivo, tarifas_json, validacion, hallazgos_json, confirma_a, creado) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            tarifa.broker,
            tarifa.plan,
            tarifa.fecha_lectura.isoformat(),
            tarifa.descargado_en,
            tarifa.url,
            tarifa.hash_fragmento,
            tarifa.vigente_desde.isoformat() if tarifa.vigente_desde else None,
            1 if tarifa.orientativo else 0,
            tarifa.estado,
            tarifa.motivo,
            tarifa.model_dump_json(),
            validacion,
            json.dumps([h.a_dict() for h in hallazgos], ensure_ascii=False),
            confirma_a,
            ahora(),
        ),
    )
    conexion.commit()
    return int(cur.lastrowid or 0)


def _fila(f: Sequence[Any]) -> dict[str, Any]:
    return {
        "id": f[0],
        "broker": f[1],
        "plan": f[2],
        "fecha_lectura": f[3],
        "descargado_en": f[4],
        "url": f[5],
        "hash_fragmento": f[6],
        "vigente_desde": f[7],
        "orientativo": bool(f[8]),
        "estado_extraccion": f[9],
        "motivo": f[10],
        "tarifa": TarifaBroker.model_validate_json(f[11]),
        "validacion": f[12],
        "hallazgos": json.loads(f[13]),
        "confirma_a": f[14],
        "creado": f[15],
    }


def listar_aceptadas(conexion: sqlite3.Connection, broker: str, plan: str, limite: int = 20) -> list[dict[str, Any]]:
    """Las lecturas que el motor puede usar (válidas o confirmadas), la más nueva primero."""
    marcas = ",".join("?" * len(ACEPTADAS))
    filas = conexion.execute(
        f"SELECT {_COLS} FROM tarifas_broker WHERE broker=? AND plan=? AND validacion IN ({marcas}) "  # noqa: S608
        "ORDER BY id DESC LIMIT ?",
        (broker, plan, *ACEPTADAS, limite),
    ).fetchall()
    return [_fila(f) for f in filas]


def ultima_aceptada(conexion: sqlite3.Connection, broker: str, plan: str) -> dict[str, Any] | None:
    lista = listar_aceptadas(conexion, broker, plan, 1)
    return lista[0] if lista else None


def ultima_lectura(conexion: sqlite3.Connection, broker: str, plan: str) -> dict[str, Any] | None:
    f = conexion.execute(
        f"SELECT {_COLS} FROM tarifas_broker WHERE broker=? AND plan=? ORDER BY id DESC LIMIT 1",  # noqa: S608
        (broker, plan),
    ).fetchone()
    return _fila(f) if f else None


def retenida_pendiente(conexion: sqlite3.Connection, broker: str, plan: str) -> dict[str, Any] | None:
    """La lectura retenida que espera confirmación: solo si es la última de ese broker (una confirmación o una
    lectura posterior la dejan atrás)."""
    ultima = ultima_lectura(conexion, broker, plan)
    return ultima if ultima is not None and ultima["validacion"] in RETENIDAS else None


def listar_lecturas(conexion: sqlite3.Connection, broker: str | None = None, limite: int = 50) -> list[dict[str, Any]]:
    if broker:
        filas = conexion.execute(
            f"SELECT {_COLS} FROM tarifas_broker WHERE broker=? ORDER BY id DESC LIMIT ?",  # noqa: S608
            (broker, limite),
        ).fetchall()
    else:
        filas = conexion.execute(
            f"SELECT {_COLS} FROM tarifas_broker ORDER BY id DESC LIMIT ?",  # noqa: S608
            (limite,),
        ).fetchall()
    return [_fila(f) for f in filas]
