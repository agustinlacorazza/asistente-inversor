"""Repositorio SQLite inmutable del seguimiento real de recomendaciones (`v4` §4.3, migración 21)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from .migraciones import ahora


def listar_corridas_aprobadas(base: sqlite3.Connection) -> list[dict[str, Any]]:
    """Lista corridas aprobadas junto con sus recomendaciones guardadas y el CCL de referencia."""
    filas = base.execute(
        "SELECT id, fecha, aprobada FROM corridas WHERE aprobada IS NOT NULL ORDER BY id ASC"
    ).fetchall()
    salida: list[dict[str, Any]] = []
    for f in filas:
        cid = int(f[0])
        recs = [
            {
                "ticker": str(r[0]),
                "clase": str(r[1]),
                "peso": float(r[2]),
                "precio": float(r[3]) if r[3] is not None else None,
                "moneda": str(r[4]),
                "ccl": float(r[5]) if r[5] is not None else None,
            }
            for r in base.execute(
                "SELECT ticker, clase, peso, precio, moneda, ccl "
                "FROM recomendaciones WHERE corrida_id=? ORDER BY ticker ASC",
                (cid,),
            ).fetchall()
        ]
        salida.append(
            {
                "corrida_id": cid,
                "fecha": str(f[1]),
                "aprobada": str(f[2]),
                "recomendaciones": recs,
            }
        )
    return salida


def existe_seguimiento(
    base: sqlite3.Connection,
    corrida_id: int,
    horizonte_meses: int,
    version_metodo: int = 1,
) -> bool:
    row = base.execute(
        """SELECT 1 FROM seguimiento_recomendaciones
           WHERE corrida_id=? AND horizonte_meses=? AND version_metodo=?""",
        (int(corrida_id), int(horizonte_meses), int(version_metodo)),
    ).fetchone()
    return row is not None


def guardar_seguimiento(base: sqlite3.Connection, item: dict[str, Any]) -> None:
    with base:
        base.execute(
            """INSERT OR IGNORE INTO seguimiento_recomendaciones (
                corrida_id, horizonte_meses, fecha_evaluacion,
                rend_recomendada, rend_fija, rend_sp500,
                incluye_flujos, procedencia_json, version_metodo, creado
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                int(item["corrida_id"]),
                int(item["horizonte_meses"]),
                str(item["fecha_evaluacion"]),
                str(item["rend_recomendada"]) if item.get("rend_recomendada") is not None else None,
                str(item["rend_fija"]) if item.get("rend_fija") is not None else None,
                str(item["rend_sp500"]) if item.get("rend_sp500") is not None else None,
                1 if item.get("incluye_flujos", True) else 0,
                json.dumps(item.get("procedencia") or [], ensure_ascii=False),
                int(item.get("version_metodo", 1)),
                ahora(),
            ),
        )


def listar_seguimiento(
    base: sqlite3.Connection,
    horizonte_meses: int = 3,
    *,
    version_metodo: int = 1,
) -> list[dict[str, Any]]:
    filas = base.execute(
        """SELECT s.corrida_id, c.fecha, s.horizonte_meses, s.fecha_evaluacion,
                  s.rend_recomendada, s.rend_fija, s.rend_sp500,
                  s.incluye_flujos, s.procedencia_json, s.version_metodo
           FROM seguimiento_recomendaciones s
           JOIN corridas c ON c.id = s.corrida_id
           WHERE s.horizonte_meses=? AND s.version_metodo=?
           ORDER BY c.fecha DESC, s.corrida_id DESC""",
        (int(horizonte_meses), int(version_metodo)),
    ).fetchall()
    return [
        {
            "corrida_id": int(f[0]),
            "fecha": str(f[1]),
            "horizonte_meses": int(f[2]),
            "fecha_evaluacion": str(f[3]),
            "rend_recomendada": f[4],
            "rend_fija": f[5],
            "rend_sp500": f[6],
            "incluye_flujos": bool(f[7]),
            "procedencia": json.loads(f[8]) if f[8] else [],
            "version_metodo": int(f[9]),
        }
        for f in filas
    ]
