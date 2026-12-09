"""Persistencia SQLite de tenencias reales, mapeos CSV e importaciones (`16` §2.11 migración 10)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from inversor.adaptadores.base.migraciones import ahora


def _filas_dict(cur: sqlite3.Cursor) -> list[dict[str, Any]]:
    cols = [d[0] for d in (cur.description or ())]
    return [dict(zip(cols, fila)) if not isinstance(fila, sqlite3.Row) else dict(fila) for fila in cur.fetchall()]


def listar_tenencias(base: sqlite3.Connection) -> list[dict[str, Any]]:
    """Devuelve todas las tenencias ordenadas de más reciente a más antigua."""
    cur = base.execute(
        """
        SELECT id, fecha, broker, ticker, tipo, cantidad, moneda, origen, creado,
               importacion_id, fila_origen, precio_promedio
        FROM tenencias
        ORDER BY fecha DESC, id DESC
        """
    )
    return _filas_dict(cur)


def agregar_tenencia(
    base: sqlite3.Connection,
    *,
    fecha: str,
    broker: str,
    ticker: str,
    tipo: str,
    cantidad: float,
    moneda: str,
    origen: str,
    precio_promedio: str | None = None,
    importacion_id: int | None = None,
    fila_origen: int | None = None,
) -> dict[str, Any]:
    """Inserta una tenencia y devuelve el registro creado."""
    creado = ahora()
    cur = base.execute(
        """
        INSERT INTO tenencias (
            fecha, broker, ticker, tipo, cantidad, moneda, origen, creado,
            importacion_id, fila_origen, precio_promedio
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            fecha,
            broker,
            ticker,
            tipo,
            float(cantidad),
            moneda,
            origen,
            creado,
            importacion_id,
            fila_origen,
            precio_promedio,
        ),
    )
    base.commit()
    tid = int(cur.lastrowid or 0)
    return {
        "id": tid,
        "fecha": fecha,
        "broker": broker,
        "ticker": ticker,
        "tipo": tipo,
        "cantidad": float(cantidad),
        "moneda": moneda,
        "origen": origen,
        "creado": creado,
        "importacion_id": importacion_id,
        "fila_origen": fila_origen,
        "precio_promedio": precio_promedio,
    }


def eliminar_tenencia(base: sqlite3.Connection, tenencia_id: int) -> bool:
    """Elimina una tenencia por id y devuelve True si existía."""
    cur = base.execute("DELETE FROM tenencias WHERE id = ?", (int(tenencia_id),))
    base.commit()
    return cur.rowcount > 0


def registrar_importacion(
    base: sqlite3.Connection,
    *,
    archivo_huella: str,
    filas: int,
    mapeo_id: int | None,
    estado: str = "confirmada",
) -> int:
    """Registra una importación guardando solo la huella SHA-256 (sin nombre de archivo)."""
    momento = ahora()
    cur = base.execute(
        """
        INSERT INTO importaciones_tenencias (momento, archivo_huella, filas, mapeo_id, estado)
        VALUES (?, ?, ?, ?, ?)
        """,
        (momento, archivo_huella, int(filas), mapeo_id, estado),
    )
    base.commit()
    return int(cur.lastrowid or 0)


def guardar_mapeo(
    base: sqlite3.Connection,
    *,
    nombre: str,
    broker: str | None,
    columnas: dict[str, str],
) -> dict[str, Any]:
    """Guarda un mapeo de columnas CSV para reutilizar en futuras importaciones."""
    creado = ahora()
    columnas_json = json.dumps(columnas, ensure_ascii=False, sort_keys=True)
    cur = base.execute(
        """
        INSERT INTO mapeos_importacion (nombre, broker, columnas_json, creado)
        VALUES (?, ?, ?, ?)
        """,
        (nombre, broker, columnas_json, creado),
    )
    base.commit()
    return {
        "id": int(cur.lastrowid or 0),
        "nombre": nombre,
        "broker": broker,
        "columnas": dict(columnas),
        "creado": creado,
    }


def listar_mapeos(base: sqlite3.Connection) -> list[dict[str, Any]]:
    """Lista mapeos guardados ordenados del más nuevo al más antiguo."""
    cur = base.execute(
        """
        SELECT id, nombre, broker, columnas_json, creado
        FROM mapeos_importacion
        ORDER BY id DESC
        """
    )
    salida: list[dict[str, Any]] = []
    for item in _filas_dict(cur):
        item["columnas"] = json.loads(str(item.pop("columnas_json")))
        salida.append(item)
    return salida


def ultimas_tenencias_importaciones(base: sqlite3.Connection, limite: int = 20) -> list[dict[str, Any]]:
    """Lista las últimas importaciones registradas."""
    cur = base.execute(
        """
        SELECT id, momento, archivo_huella, filas, mapeo_id, estado
        FROM importaciones_tenencias
        ORDER BY id DESC
        LIMIT ?
        """,
        (int(limite),),
    )
    return _filas_dict(cur)


def ultimos_precios_por_ticker(base: sqlite3.Connection) -> dict[str, tuple[float, str, str]]:
    """Devuelve {ticker: (valor, fecha, fuente)} con el último registro guardado de cada serie."""
    cur = base.execute(
        """
        SELECT p.serie, p.valor, p.fecha, p.fuente
        FROM series p
        INNER JOIN (
            SELECT serie, MAX(fecha) AS max_fecha
            FROM series
            GROUP BY serie
        ) m ON p.serie = m.serie AND p.fecha = m.max_fecha
        ORDER BY p.serie ASC
        """
    )
    return {
        str(f["serie"]).upper(): (float(f["valor"]), str(f["fecha"]), str(f["fuente"] or "local"))
        for f in _filas_dict(cur)
    }


def corridas_con_recomendacion(base: sqlite3.Connection, limite: int = 24) -> list[dict[str, Any]]:
    """Devuelve corridas históricas con recomendación para evaluar resultados a 1/3/6/12 meses."""
    cur = base.execute(
        """
        SELECT id, fecha, json
        FROM corridas
        WHERE json IS NOT NULL AND json <> '{}'
        ORDER BY fecha DESC, id DESC
        LIMIT ?
        """,
        (int(limite),),
    )
    return _filas_dict(cur)


def serie_precios_ordenada(base: sqlite3.Connection, serie: str) -> list[tuple[str, float]]:
    """Devuelve [(fecha, valor)] ordenada ascendente para una serie."""
    cur = base.execute(
        """
        SELECT fecha, valor
        FROM series
        WHERE UPPER(serie) = UPPER(?)
        ORDER BY fecha ASC
        """,
        (serie,),
    )
    return [(str(f["fecha"]), float(f["valor"])) for f in _filas_dict(cur)]
