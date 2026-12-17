"""Repositorio SQLite de propuestas de IA, consultas y aprobaciones de decisión (v4 §5.5)."""

from __future__ import annotations

import json
from typing import Any

from .migraciones import ahora


def guardar_propuestas(
    base: Any,
    corrida_id: int,
    analisis_version: int,
    propuestas: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Inserta propuestas inmutables en `propuestas_ia` y las devuelve con su `id` asignado."""
    if not propuestas:
        return []
    momento = ahora()
    guardadas: list[dict[str, Any]] = []
    with base:
        for p in propuestas:
            ev_json = json.dumps(list(p.get("evidencia") or ()), ensure_ascii=False)
            lim_raw = p.get("limite")
            lim_json = json.dumps(lim_raw, ensure_ascii=False) if lim_raw is not None else None
            cur = base.execute(
                "INSERT INTO propuestas_ia ("
                "corrida_id, analisis_version, origen, consulta_id, grupo, objetivo, "
                "tipo_objetivo, pedido_pp, aplicable_pp, motivo, evidencia_json, estado, limite_json, creado"
                ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    int(corrida_id),
                    int(analisis_version),
                    str(p.get("origen") or "analisis"),
                    p.get("consulta_id"),
                    str(p.get("grupo") or ""),
                    str(p["objetivo"]),
                    str(p.get("tipo_objetivo") or "desconocido"),
                    float(p["pedido_pp"]),
                    float(p["aplicable_pp"]),
                    str(p.get("motivo") or ""),
                    ev_json,
                    str(p["estado"]),
                    lim_json,
                    momento,
                ),
            )
            copia = dict(p)
            copia["id"] = int(cur.lastrowid)
            copia["creado"] = momento
            guardadas.append(copia)
    return guardadas


def listar_propuestas(
    base: Any,
    corrida_id: int,
    analisis_version: int | None = None,
) -> list[dict[str, Any]]:
    """Lista filas de `propuestas_ia` para la corrida (y versión indicada o la más reciente)."""
    ver = analisis_version
    if ver is None:
        fila = base.execute(
            "SELECT MAX(analisis_version) FROM propuestas_ia WHERE corrida_id=?",
            (int(corrida_id),),
        ).fetchone()
        if not fila or fila[0] is None:
            return []
        ver = int(fila[0])

    filas = base.execute(
        "SELECT id, corrida_id, analisis_version, origen, consulta_id, grupo, objetivo, "
        "tipo_objetivo, pedido_pp, aplicable_pp, motivo, evidencia_json, estado, limite_json, creado "
        "FROM propuestas_ia WHERE corrida_id=? AND analisis_version=? ORDER BY id ASC",
        (int(corrida_id), int(ver)),
    ).fetchall()

    salida: list[dict[str, Any]] = []
    for f in filas:
        ev = json.loads(f[11]) if f[11] else []
        lim = json.loads(f[13]) if f[13] else None
        salida.append(
            {
                "id": int(f[0]),
                "corrida_id": int(f[1]),
                "analisis_version": int(f[2]),
                "origen": str(f[3]),
                "consulta_id": f[4],
                "grupo": str(f[5]),
                "objetivo": str(f[6]),
                "tipo_objetivo": str(f[7]),
                "pedido_pp": float(f[8]),
                "aplicable_pp": float(f[9]),
                "motivo": str(f[10]),
                "evidencia": ev,
                "estado": str(f[12]),
                "limite": lim,
                "creado": str(f[14]),
            }
        )
    return salida
