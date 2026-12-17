"""Repositorio SQLite de catálogo de instrumentos y verificaciones de cronogramas (`v4` §4.1)."""

from __future__ import annotations

import sqlite3
from typing import Any

from .migraciones import ahora


def sincronizar_instrumentos(base: sqlite3.Connection, items: list[dict[str, Any]]) -> None:
    """Actualiza el catálogo materializado `instrumentos` (no borra otros datos)."""
    momento = ahora()
    with base:
        for it in items:
            base.execute(
                """INSERT INTO instrumentos (
                    ticker, tipo, emisor, ley, moneda_emision, moneda_pago, indexacion,
                    vencimiento, lamina_minima, estado, fuente_prospecto, actualizado
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(ticker) DO UPDATE SET
                    tipo=excluded.tipo,
                    emisor=excluded.emisor,
                    ley=excluded.ley,
                    moneda_emision=excluded.moneda_emision,
                    moneda_pago=excluded.moneda_pago,
                    indexacion=excluded.indexacion,
                    vencimiento=excluded.vencimiento,
                    lamina_minima=excluded.lamina_minima,
                    estado=excluded.estado,
                    fuente_prospecto=excluded.fuente_prospecto,
                    actualizado=excluded.actualizado""",
                (
                    str(it["ticker"]),
                    str(it["tipo"]),
                    str(it["emisor"]),
                    it.get("ley"),
                    str(it["moneda_emision"]),
                    str(it["moneda_pago"]),
                    str(it["indexacion"]),
                    it.get("vencimiento"),
                    it.get("lamina_minima"),
                    str(it["estado"]),
                    it.get("fuente_prospecto"),
                    momento,
                ),
            )


def listar_instrumentos(base: sqlite3.Connection, tipo: str | None = None) -> list[dict[str, Any]]:
    sql = (
        "SELECT ticker, tipo, emisor, ley, moneda_emision, moneda_pago, indexacion, "
        "vencimiento, lamina_minima, estado, fuente_prospecto, actualizado FROM instrumentos"
    )
    params: list[Any] = []
    if tipo:
        sql += " WHERE tipo = ?"
        params.append(tipo)
    sql += " ORDER BY ticker ASC"
    return [
        {
            "ticker": str(f[0]),
            "tipo": str(f[1]),
            "emisor": str(f[2]),
            "ley": f[3],
            "moneda_emision": str(f[4]),
            "moneda_pago": str(f[5]),
            "indexacion": str(f[6]),
            "vencimiento": f[7],
            "lamina_minima": f[8],
            "estado": str(f[9]),
            "fuente_prospecto": f[10],
            "actualizado": str(f[11]),
        }
        for f in base.execute(sql, params).fetchall()
    ]


def registrar_verificacion(
    base: sqlite3.Connection,
    *,
    ticker: str,
    fecha: str,
    tipo: str,
    referencia: str,
    campo: str,
    esperado: str | None,
    obtenido: str | None,
    tolerancia: str | None,
    resultado: str,
) -> int:
    with base:
        cur = base.execute(
            """INSERT INTO verificaciones_cronograma (
                ticker, fecha, tipo, referencia, campo, esperado, obtenido, tolerancia, resultado, creado
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                ticker,
                fecha,
                tipo,
                referencia,
                campo,
                esperado,
                obtenido,
                tolerancia,
                resultado,
                ahora(),
            ),
        )
        return int(cur.lastrowid or 0)


def listar_verificaciones(base: sqlite3.Connection, limite: int = 50) -> list[dict[str, Any]]:
    filas = base.execute(
        """SELECT id, ticker, fecha, tipo, referencia, campo, esperado, obtenido, tolerancia, resultado, creado
           FROM verificaciones_cronograma ORDER BY id DESC LIMIT ?""",
        (int(limite),),
    ).fetchall()
    return [
        {
            "id": int(f[0]),
            "ticker": str(f[1]),
            "fecha": str(f[2]),
            "tipo": str(f[3]),
            "referencia": str(f[4]),
            "campo": str(f[5]),
            "esperado": f[6],
            "obtenido": f[7],
            "tolerancia": f[8],
            "resultado": str(f[9]),
            "creado": str(f[10]),
        }
        for f in filas
    ]
