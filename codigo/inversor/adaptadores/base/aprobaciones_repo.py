"""Repositorio SQLite de aprobaciones de decisión (`aprobaciones_decision`, v4 §5.4-5.5)."""

from __future__ import annotations

import json
from typing import Any

from .migraciones import ahora


def guardar_aprobacion(
    base: Any,
    corrida_id: int,
    huella_contexto: str,
    entrada: dict[str, Any],
    resultado: dict[str, Any],
    coincide: bool,
) -> dict[str, Any]:
    """Inserta una aprobación inmutable en `aprobaciones_decision`."""
    momento = ahora()
    with base:
        cur = base.execute(
            "INSERT INTO aprobaciones_decision ("
            "corrida_id, huella_contexto, entrada_json, resultado_json, coincide, momento"
            ") VALUES (?,?,?,?,?,?)",
            (
                int(corrida_id),
                str(huella_contexto),
                json.dumps(entrada, ensure_ascii=False, sort_keys=True),
                json.dumps(resultado, ensure_ascii=False, sort_keys=True),
                1 if coincide else 0,
                momento,
            ),
        )
        aid = int(cur.lastrowid)
    return {
        "aprobacion_id": aid,
        "corrida_id": int(corrida_id),
        "huella_contexto": str(huella_contexto),
        "coincide": bool(coincide),
        "momento": momento,
    }


def ultima_aprobacion(base: Any, corrida_id: int | None = None) -> dict[str, Any] | None:
    """Devuelve la última aprobación registrada (opcionalmente filtrada por corrida)."""
    if corrida_id is not None:
        fila = base.execute(
            "SELECT id, corrida_id, huella_contexto, entrada_json, resultado_json, coincide, momento "
            "FROM aprobaciones_decision WHERE corrida_id=? ORDER BY id DESC LIMIT 1",
            (int(corrida_id),),
        ).fetchone()
    else:
        fila = base.execute(
            "SELECT id, corrida_id, huella_contexto, entrada_json, resultado_json, coincide, momento "
            "FROM aprobaciones_decision ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if not fila:
        return None
    return {
        "aprobacion_id": int(fila[0]),
        "corrida_id": int(fila[1]),
        "huella_contexto": str(fila[2]),
        "entrada": json.loads(fila[3]),
        "resultado": json.loads(fila[4]),
        "coincide": bool(fila[5]),
        "momento": str(fila[6]),
    }


def leer_aprobacion(base: Any, aprobacion_id: int) -> dict[str, Any] | None:
    """Devuelve una aprobación registrada por ID o `None`."""
    fila = base.execute(
        "SELECT id, corrida_id, huella_contexto, entrada_json, resultado_json, coincide, momento "
        "FROM aprobaciones_decision WHERE id=?",
        (int(aprobacion_id),),
    ).fetchone()
    if not fila:
        return None
    return {
        "aprobacion_id": int(fila[0]),
        "corrida_id": int(fila[1]),
        "huella_contexto": str(fila[2]),
        "entrada": json.loads(fila[3]),
        "resultado": json.loads(fila[4]),
        "coincide": bool(fila[5]),
        "momento": str(fila[6]),
    }
