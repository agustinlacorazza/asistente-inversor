"""Estudios económicos guardados (append-only: un estudio nuevo no pisa a los anteriores)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from inversor.adaptadores.base.migraciones import ahora


def guardar_estudio(conexion: sqlite3.Connection, estudio: dict[str, Any], corrida_id: int | None) -> int:
    cur = conexion.execute(
        "INSERT INTO estudios_economicos (corrida_id, fecha, estado, version_estudio, contenido_json, "
        "proveedores_json, costo_usd, creado) VALUES (?,?,?,?,?,?,?,?)",
        (
            corrida_id,
            estudio["fecha"],
            estudio["estado"],
            str(estudio.get("version") or "1"),
            json.dumps(estudio, ensure_ascii=False),
            json.dumps(estudio.get("proveedores") or [], ensure_ascii=False),
            str(estudio.get("costo_usd") or "0"),
            ahora(),
        ),
    )
    conexion.commit()
    return int(cur.lastrowid or 0)


def _fila(f: sqlite3.Row | tuple[Any, ...]) -> dict[str, Any]:
    return {
        "id": f[0],
        "corrida_id": f[1],
        "fecha": f[2],
        "estado": f[3],
        "version": f[4],
        "contenido": json.loads(f[5]),
        "costo_usd": f[6],
        "creado": f[7],
    }


def leer_estudio(conexion: sqlite3.Connection, estudio_id: int) -> dict[str, Any] | None:
    f = conexion.execute(
        "SELECT id, corrida_id, fecha, estado, version_estudio, contenido_json, costo_usd, creado "
        "FROM estudios_economicos WHERE id=?",
        (estudio_id,),
    ).fetchone()
    return _fila(f) if f else None


def leer_estudio_vigente(conexion: sqlite3.Connection) -> dict[str, Any] | None:
    """El último estudio que sirve (`ok` o `parcial`); un intento fallido no reemplaza al anterior."""
    f = conexion.execute(
        "SELECT id, corrida_id, fecha, estado, version_estudio, contenido_json, costo_usd, creado "
        "FROM estudios_economicos WHERE estado IN ('ok','parcial') ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return _fila(f) if f else None


def listar_estudios(conexion: sqlite3.Connection, limite: int = 50) -> list[dict[str, Any]]:
    filas = conexion.execute(
        "SELECT id, fecha, estado, version_estudio, costo_usd, creado, proveedores_json FROM estudios_economicos "
        "ORDER BY id DESC LIMIT ?",
        (limite,),
    ).fetchall()
    return [
        {
            "id": f[0],
            "fecha": f[1],
            "estado": f[2],
            "version": f[3],
            "costo_usd": f[4],
            "creado": f[5],
            "proveedores": json.loads(f[6]),
        }
        for f in filas
    ]
