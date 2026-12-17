"""Consultas y escrituras SQLite de telemetría IA, cuota diaria, caché y contadores de seguridad (`16` §2.11)."""

from __future__ import annotations

import json
from typing import Any


def leer_contador_seguridad(base: Any, clave: str) -> dict[str, Any]:
    fila = base.execute(
        "SELECT fallos, bloqueado_hasta, actualizado FROM contadores_seguridad WHERE clave=?",
        (clave,),
    ).fetchone()
    if not fila:
        return {"intentos_fallidos": 0, "bloqueado_hasta": None, "actualizado": None}
    return {
        "intentos_fallidos": int(fila[0] or 0),
        "bloqueado_hasta": fila[1],
        "actualizado": fila[2],
    }


def guardar_contador_seguridad(
    base: Any,
    clave: str,
    *,
    intentos_fallidos: int,
    bloqueado_hasta: str | None,
    actualizado: str,
) -> None:
    with base:
        base.execute(
            """INSERT INTO contadores_seguridad (clave, fallos, bloqueado_hasta, actualizado)
            VALUES (?,?,?,?)
            ON CONFLICT(clave) DO UPDATE SET
                fallos=excluded.fallos,
                bloqueado_hasta=excluded.bloqueado_hasta,
                actualizado=excluded.actualizado""",
            (clave, int(intentos_fallidos), bloqueado_hasta, actualizado),
        )


def sumar_cuota_ia(
    base: Any,
    *,
    proveedor: str,
    clave_huella: str,
    modelo: str,
    dia: str,
    pedidos: int,
    tokens: int,
) -> tuple[int, int]:
    """Incrementa de manera atómica pedidos y tokens diarios (`16` D-15, `15` §6.1)."""
    with base:
        fila = base.execute(
            """INSERT INTO cuota_ia (proveedor, clave_huella, modelo, dia, pedidos, tokens)
            VALUES (?,?,?,?,?,?)
            ON CONFLICT(proveedor, clave_huella, modelo, dia) DO UPDATE SET
                pedidos = cuota_ia.pedidos + excluded.pedidos,
                tokens = cuota_ia.tokens + excluded.tokens
            RETURNING pedidos, tokens""",
            (proveedor, clave_huella, modelo, dia, int(pedidos), int(tokens)),
        ).fetchone()
    return int(fila[0]), int(fila[1])


def leer_cuota_ia(
    base: Any,
    *,
    proveedor: str,
    clave_huella: str,
    modelo: str,
    dia: str,
) -> tuple[int, int]:
    fila = base.execute(
        "SELECT pedidos, tokens FROM cuota_ia WHERE proveedor=? AND clave_huella=? AND modelo=? AND dia=?",
        (proveedor, clave_huella, modelo, dia),
    ).fetchone()
    return (int(fila[0]), int(fila[1])) if fila else (0, 0)


def registrar_llamada_ia_v3(
    base: Any,
    *,
    momento: str,
    trabajo_id: str | None,
    proveedor: str,
    modelo: str,
    nivel: str,
    tarea: str,
    seccion: str | None,
    estado: str,
    tipo_error: str | None,
    http_estado: int | None,
    intento: int,
    respaldo_de: str | None,
    desde_cache: bool,
    latencia_ms: int,
    primer_token_ms: int | None,
    tokens_entrada: int,
    tokens_salida: int,
    entrada_cacheada: int,
    busquedas: int,
    costo_usd: float,
    corrida_id: int | None = None,
) -> None:
    """Inserta un intento en `llamadas_ia` dejando `respuesta` siempre NULL (`16` D-09)."""
    with base:
        base.execute(
            """INSERT INTO llamadas_ia (
                corrida_id, rol, respuesta, tokens_entrada, tokens_salida, costo_usd,
                momento, trabajo_id, proveedor, modelo, nivel, tarea, seccion, estado,
                tipo_error, http_estado, intento, respaldo_de, desde_cache,
                latencia_ms, primer_token_ms, entrada_cacheada, busquedas
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                corrida_id,
                tarea,
                None,  # D-09: nunca guardar contenido de pedidos o respuestas
                int(tokens_entrada),
                int(tokens_salida),
                float(costo_usd),
                momento,
                trabajo_id,
                proveedor,
                modelo,
                nivel,
                tarea,
                seccion,
                estado,
                tipo_error,
                http_estado,
                int(intento),
                respaldo_de,
                1 if desde_cache else 0,
                int(latencia_ms),
                primer_token_ms,
                int(entrada_cacheada),
                int(busquedas),
            ),
        )


def listar_llamadas_ia_desde(base: Any, desde_iso: str) -> list[dict[str, Any]]:
    filas = base.execute(
        """SELECT momento, trabajo_id, proveedor, modelo, nivel, tarea, seccion, estado,
                  tipo_error, http_estado, intento, respaldo_de, desde_cache,
                  latencia_ms, primer_token_ms, tokens_entrada, tokens_salida,
                  entrada_cacheada, busquedas, costo_usd
           FROM llamadas_ia
           WHERE momento IS NOT NULL AND momento >= ?
           ORDER BY momento ASC""",
        (desde_iso,),
    ).fetchall()
    claves = (
        "momento",
        "trabajo_id",
        "proveedor",
        "modelo",
        "nivel",
        "tarea",
        "seccion",
        "estado",
        "tipo_error",
        "http_estado",
        "intento",
        "respaldo_de",
        "desde_cache",
        "latencia_ms",
        "primer_token_ms",
        "tokens_entrada",
        "tokens_salida",
        "entrada_cacheada",
        "busquedas",
        "costo_usd",
    )
    return [dict(zip(claves, fila)) for fila in filas]


def leer_cache_ia(base: Any, clave: str, ahora_iso: str) -> dict[str, Any] | None:
    fila = base.execute(
        "SELECT respuesta_json, expira FROM cache_ia WHERE clave=?",
        (clave,),
    ).fetchone()
    if not fila:
        return None
    if str(fila[1]) <= ahora_iso:
        with base:
            base.execute("DELETE FROM cache_ia WHERE clave=?", (clave,))
        return None
    return json.loads(fila[0])


def guardar_cache_ia(base: Any, clave: str, respuesta: dict[str, Any], creado_iso: str, expira_iso: str) -> None:
    crudo = json.dumps(respuesta, ensure_ascii=False)
    with base:
        base.execute(
            """INSERT INTO cache_ia (clave, respuesta_json, creado, expira)
            VALUES (?,?,?,?)
            ON CONFLICT(clave) DO UPDATE SET
                respuesta_json=excluded.respuesta_json,
                creado=excluded.creado,
                expira=excluded.expira""",
            (clave, crudo, creado_iso, expira_iso),
        )


def purgar_cache_ia(base: Any, ahora_iso: str) -> int:
    with base:
        cur = base.execute("DELETE FROM cache_ia WHERE expira <= ?", (ahora_iso,))
    return int(cur.rowcount or 0)


def listar_muestras_velocidad_ia(
    base: Any,
    proveedor: str,
    modelo: str,
    *,
    limite: int = 30,
) -> list[dict[str, Any]]:
    """Lee las últimas N llamadas exitosas de `llamadas_ia` para estimación de velocidad (E32)."""
    filas = base.execute(
        """SELECT latencia_ms, tokens_entrada, tokens_salida, momento
           FROM llamadas_ia
           WHERE proveedor=? AND modelo=? AND estado='ok' AND COALESCE(desde_cache, 0)=0
                 AND COALESCE(latencia_ms, 0) > 0 AND COALESCE(tokens_salida, 0) > 0
           ORDER BY rowid DESC
           LIMIT ?""",
        (proveedor, modelo, int(max(1, limite))),
    ).fetchall()
    # Devolver cronológico (más antiguo -> más reciente) para cálculo EWMA
    return [
        {
            "duracion_ms": int(f[0]),
            "tokens_entrada": int(f[1] or 0),
            "tokens_salida": int(f[2]),
            "momento": str(f[3] or ""),
        }
        for f in reversed(filas)
    ]


def ultimo_uso_modelo_ia(base: Any, proveedor: str, modelo: str) -> str | None:
    """Retorna el timestamp ISO de la última inferencia exitosa del modelo o `None`."""
    fila = base.execute(
        """SELECT MAX(momento)
           FROM llamadas_ia
           WHERE proveedor=? AND modelo=? AND estado='ok' AND COALESCE(desde_cache, 0)=0""",
        (proveedor, modelo),
    ).fetchone()
    return str(fila[0]) if fila and fila[0] else None
