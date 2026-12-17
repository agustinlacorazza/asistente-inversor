"""Repositorio SQLite inmutable de lotes, órdenes y eventos de orden (`v4` §4.4, migración 19)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from .migraciones import ahora


def _evento_a_dict(fila: Any) -> dict[str, Any]:
    return {
        "id": int(fila[0]),
        "orden_id": int(fila[1]),
        "estado": str(fila[2]),
        "detalle": json.loads(fila[3]) if fila[3] else {},
        "momento": str(fila[4]),
    }


def _armar_orden(base: sqlite3.Connection, fila: Any) -> dict[str, Any]:
    oid = int(fila[0])
    evs = [
        _evento_a_dict(e)
        for e in base.execute(
            "SELECT id, orden_id, estado, detalle_json, momento FROM eventos_orden WHERE orden_id=? ORDER BY id ASC",
            (oid,),
        ).fetchall()
    ]
    estado_actual = evs[-1]["estado"] if evs else "borrador"
    precio_ref = str(fila[5])
    precio_vigente = str(fila[5])
    for ev in evs:
        det = ev.get("detalle") or {}
        if ev == evs[0] and det.get("precio_referencia"):
            precio_ref = str(det["precio_referencia"])
        if det.get("precio_limite"):
            precio_vigente = str(det["precio_limite"])
    return {
        "id": oid,
        "lote_id": int(fila[1]),
        "ticker": str(fila[2]),
        "lado": str(fila[3]),
        "cantidad": int(fila[4]),
        "precio_limite": precio_vigente,
        "precio_referencia": precio_ref,
        "tolerancia_pct": str(fila[6]),
        "monto_estimado": str(fila[7]),
        "costo_estimado": str(fila[8]) if fila[8] is not None else None,
        "creado": str(fila[9]),
        "estado": estado_actual,
        "eventos": evs,
    }


def crear_lote_con_ordenes(
    base: sqlite3.Connection,
    *,
    corrida_id: int,
    aprobacion_id: int,
    broker: str,
    entorno: str,
    ordenes: list[dict[str, Any]],
) -> dict[str, Any]:
    momento = ahora()
    with base:
        cur_lote = base.execute(
            "INSERT INTO lotes_orden (corrida_id, aprobacion_id, broker, entorno, creado) VALUES (?,?,?,?,?)",
            (int(corrida_id), int(aprobacion_id), broker, entorno, momento),
        )
        lote_id = int(cur_lote.lastrowid or 0)
        for item in ordenes:
            cur_ord = base.execute(
                "INSERT INTO ordenes_v4 ("
                "lote_id, ticker, lado, cantidad, precio_limite, tolerancia_pct, "
                "monto_estimado, costo_estimado, creado"
                ") VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    lote_id,
                    str(item["ticker"]),
                    str(item["lado"]),
                    int(item["cantidad"]),
                    str(item["precio_limite"]),
                    str(item["tolerancia_pct"]),
                    str(item["monto_estimado"]),
                    str(item["costo_estimado"]) if item.get("costo_estimado") is not None else None,
                    momento,
                ),
            )
            orden_id = int(cur_ord.lastrowid or 0)
            det = {
                "accion": "creada",
                "precio_referencia": str(item.get("precio_referencia") or item["precio_limite"]),
                "precio_limite": str(item["precio_limite"]),
                "clase": str(item.get("clase") or ""),
            }
            base.execute(
                "INSERT INTO eventos_orden (orden_id, estado, detalle_json, momento) VALUES (?,?,?,?)",
                (orden_id, "borrador", json.dumps(det, ensure_ascii=False), momento),
            )
    return leer_lote(base, lote_id)  # type: ignore[return-value]


def leer_lote(base: sqlite3.Connection, lote_id: int) -> dict[str, Any] | None:
    fila = base.execute(
        "SELECT id, corrida_id, aprobacion_id, broker, entorno, creado FROM lotes_orden WHERE id=?",
        (int(lote_id),),
    ).fetchone()
    if not fila:
        return None
    filas_ord = base.execute(
        "SELECT id, lote_id, ticker, lado, cantidad, precio_limite, tolerancia_pct, "
        "monto_estimado, costo_estimado, creado FROM ordenes_v4 WHERE lote_id=? ORDER BY id ASC",
        (int(lote_id),),
    ).fetchall()
    return {
        "id": int(fila[0]),
        "corrida_id": int(fila[1]),
        "aprobacion_id": int(fila[2]),
        "broker": str(fila[3]),
        "entorno": str(fila[4]),
        "creado": str(fila[5]),
        "ordenes": [_armar_orden(base, o) for o in filas_ord],
    }


def listar_lotes(base: sqlite3.Connection, limite: int = 20) -> list[dict[str, Any]]:
    filas = base.execute(
        "SELECT id FROM lotes_orden ORDER BY id DESC LIMIT ?",
        (int(max(1, limite)),),
    ).fetchall()
    salida: list[dict[str, Any]] = []
    for (lid,) in filas:
        lote = leer_lote(base, int(lid))
        if lote is not None:
            salida.append(lote)
    return salida


def leer_orden(base: sqlite3.Connection, orden_id: int) -> dict[str, Any] | None:
    fila = base.execute(
        "SELECT id, lote_id, ticker, lado, cantidad, precio_limite, tolerancia_pct, "
        "monto_estimado, costo_estimado, creado FROM ordenes_v4 WHERE id=?",
        (int(orden_id),),
    ).fetchone()
    if not fila:
        return None
    lote = base.execute(
        "SELECT broker, entorno, corrida_id, aprobacion_id FROM lotes_orden WHERE id=?",
        (int(fila[1]),),
    ).fetchone()
    orden = _armar_orden(base, fila)
    if lote:
        orden["broker"] = str(lote[0])
        orden["entorno"] = str(lote[1])
        orden["corrida_id"] = int(lote[2])
        orden["aprobacion_id"] = int(lote[3])
    return orden


def agregar_evento_orden(
    base: sqlite3.Connection,
    orden_id: int,
    *,
    estado: str,
    detalle: dict[str, Any],
) -> dict[str, Any] | None:
    momento = ahora()
    with base:
        base.execute(
            "INSERT INTO eventos_orden (orden_id, estado, detalle_json, momento) VALUES (?,?,?,?)",
            (int(orden_id), estado, json.dumps(detalle, ensure_ascii=False), momento),
        )
    return leer_orden(base, orden_id)


def listar_ordenes_para_tope_mensual(base: sqlite3.Connection) -> list[dict[str, Any]]:
    """Devuelve el último estado, monto efectivo y momento de cada orden de `ordenes_v4`."""
    filas = base.execute(
        "SELECT id, monto_estimado FROM ordenes_v4 ORDER BY id ASC",
    ).fetchall()
    salida: list[dict[str, Any]] = []
    for oid, monto_est in filas:
        ev = base.execute(
            "SELECT estado, detalle_json, momento FROM eventos_orden WHERE orden_id=? ORDER BY id DESC LIMIT 1",
            (int(oid),),
        ).fetchone()
        if not ev:
            continue
        det = json.loads(ev[1]) if ev[1] else {}
        monto_ev = det.get("monto_ejecutado") or monto_est
        salida.append({"estado": str(ev[0]), "monto_ars": str(monto_ev), "momento": str(ev[2])})
    return salida


def registrar_operacion_manual(
    base: sqlite3.Connection,
    *,
    fecha: str,
    broker: str,
    ticker: str,
    operacion: str,
    cantidad: float,
    precio: float,
    moneda: str = "ARS",
    comision: float | None = None,
    origen: str = "orden_manual",
    corrida_id: int | None = None,
) -> int:
    momento = ahora()
    with base:
        cur = base.execute(
            "INSERT INTO operaciones ("
            "fecha, broker, ticker, operacion, cantidad, precio, moneda, comision, origen, corrida_id, creado"
            ") VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                fecha,
                broker,
                ticker,
                operacion,
                float(cantidad),
                float(precio),
                moneda,
                comision,
                origen,
                corrida_id,
                momento,
            ),
        )
        return int(cur.lastrowid or 0)
