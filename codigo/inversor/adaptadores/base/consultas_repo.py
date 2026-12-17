"""Repositorio SQLite de consultas cortas a IA (`consultas_ia`) y métricas de calidad/costo (v4 §4.5, §5.5)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from .migraciones import ahora


def crear_consulta(
    base: Any,
    corrida_id: int,
    analisis_version: int | None,
    chip: str | None,
    pregunta_saneada: str,
) -> dict[str, Any]:
    """Inserta una consulta saneada en estado `en_curso` y devuelve su registro."""
    momento = ahora()
    with base:
        cur = base.execute(
            "INSERT INTO consultas_ia (corrida_id, analisis_version, chip, pregunta_saneada, estado, creado) "
            "VALUES (?,?,?,?,?,?)",
            (
                int(corrida_id),
                int(analisis_version) if analisis_version is not None else None,
                chip,
                pregunta_saneada,
                "en_curso",
                momento,
            ),
        )
        cid = int(cur.lastrowid)
    return leer_consulta(base, cid)  # type: ignore[return-value]


def cerrar_consulta(
    base: Any,
    consulta_id: int,
    *,
    estado: str,
    respuesta: dict[str, Any] | None = None,
    proveedor: str | None = None,
    costo_usd: str | None = None,
) -> dict[str, Any] | None:
    """Actualiza solo las columnas de cierre permitidas por el trigger `trg_consultas_ia_solo_cierre`."""
    momento = ahora()
    resp_json = json.dumps(respuesta, ensure_ascii=False) if respuesta is not None else None
    with base:
        base.execute(
            "UPDATE consultas_ia SET estado=?, respuesta_json=?, proveedor=?, costo_usd=?, cerrado=? WHERE id=?",
            (estado, resp_json, proveedor, costo_usd, momento, int(consulta_id)),
        )
    return leer_consulta(base, consulta_id)


def _a_dict_consulta(fila: Any) -> dict[str, Any]:
    resp = json.loads(fila[6]) if fila[6] else {}
    return {
        "id": int(fila[0]),
        "corrida_id": int(fila[1]),
        "analisis_version": int(fila[2]) if fila[2] is not None else None,
        "chip": fila[3],
        "pregunta_saneada": str(fila[4] or ""),
        "estado": str(fila[5]),
        "parrafos": list(resp.get("parrafos") or ()),
        "propuestas_creadas": int(resp.get("propuestas_creadas") or 0),
        "motivo_error": resp.get("motivo_error"),
        "proveedor": fila[7],
        "costo_usd": fila[8],
        "creado": str(fila[9]),
        "cerrado": fila[10],
    }


def leer_consulta(base: Any, consulta_id: int) -> dict[str, Any] | None:
    fila = base.execute(
        "SELECT id, corrida_id, analisis_version, chip, pregunta_saneada, estado, respuesta_json, "
        "proveedor, costo_usd, creado, cerrado FROM consultas_ia WHERE id=?",
        (int(consulta_id),),
    ).fetchone()
    return _a_dict_consulta(fila) if fila else None


def listar_consultas(base: Any, corrida_id: int, limite: int = 20) -> list[dict[str, Any]]:
    filas = base.execute(
        "SELECT id, corrida_id, analisis_version, chip, pregunta_saneada, estado, respuesta_json, "
        "proveedor, costo_usd, creado, cerrado "
        "FROM consultas_ia WHERE corrida_id=? ORDER BY id DESC LIMIT ?",
        (int(corrida_id), int(max(1, limite))),
    ).fetchall()
    return [_a_dict_consulta(f) for f in filas]


def agregar_metricas_ia_ventana(
    base: Any,
    *,
    meses: int = 3,
    ahora_utc: datetime | None = None,
) -> dict[str, Any]:
    """Lee agregados crudos de `llamadas_ia`, `analisis_ia`, `secciones_ia` y `propuestas_ia`."""
    ref = ahora_utc or datetime.now(timezone.utc)
    inicio_ventana = (ref - timedelta(days=30 * max(1, meses))).strftime("%Y-%m-%dT%H:%M:%SZ")
    inicio_mes = ref.replace(day=1, hour=0, minute=0, second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")

    llamadas = base.execute(
        """SELECT proveedor, modelo, nivel, tarea, estado, COALESCE(desde_cache, 0),
                  COALESCE(respaldo_de, ''), COALESCE(tokens_entrada, 0),
                  COALESCE(tokens_salida, 0), COALESCE(costo_usd, 0.0), momento
           FROM llamadas_ia
           WHERE momento IS NOT NULL AND momento >= ?""",
        (inicio_ventana,),
    ).fetchall()

    llamadas_mes = base.execute(
        """SELECT COALESCE(SUM(costo_usd), 0.0)
           FROM llamadas_ia
           WHERE momento IS NOT NULL AND momento >= ?""",
        (inicio_mes,),
    ).fetchone()
    gastado_mes = Decimal(str(llamadas_mes[0] if llamadas_mes and llamadas_mes[0] is not None else 0))

    analisis_rows = base.execute(
        """SELECT id, corrida_id, version, proveedor, modelo, estado, creado
           FROM analisis_ia
           WHERE creado >= ?
           ORDER BY id DESC
           LIMIT 20""",
        (inicio_ventana,),
    ).fetchall()

    analisis_items: list[dict[str, Any]] = []
    for a in analisis_rows:
        aid = int(a[0])
        cid = int(a[1])
        ver = int(a[2])
        sec_rows = base.execute(
            "SELECT estado, COALESCE(quitadas, 0), contenido_json FROM secciones_ia WHERE analisis_id=?",
            (aid,),
        ).fetchall()
        quitadas_tot = sum(int(s[1] or 0) for s in sec_rows)
        hechos_tot = 0
        for s in sec_rows:
            if s[2]:
                try:
                    cont = json.loads(s[2])
                    notas = cont.get("notas") if isinstance(cont, dict) else None
                    if isinstance(notas, list):
                        hechos_tot += len(notas)
                except ValueError:
                    pass
        props_rows = base.execute(
            "SELECT estado FROM propuestas_ia WHERE corrida_id=? AND analisis_version=?",
            (cid, ver),
        ).fetchall()
        total_props = len(props_rows)
        sin_resp = sum(1 for p in props_rows if str(p[0]) == "sin_respaldo")
        acotadas = sum(1 for p in props_rows if str(p[0]) == "acotada")
        aplicables = sum(1 for p in props_rows if str(p[0]) == "aplicable")
        citas_base = hechos_tot + quitadas_tot
        pct_citas = round(hechos_tot * 100.0 / citas_base, 1) if citas_base > 0 else 100.0
        analisis_items.append(
            {
                "analisis_id": aid,
                "corrida_id": cid,
                "version": ver,
                "proveedor": a[3],
                "modelo": a[4],
                "estado": str(a[5]),
                "creado": str(a[6]),
                "pct_citas_validas": pct_citas,
                "marcas_invalidas_reemplazadas": quitadas_tot,
                "sin_respaldo": sin_resp,
                "acotadas": acotadas,
                "aplicables": aplicables,
                "total_propuestas": total_props,
            }
        )

    return {
        "gastado_mes": gastado_mes,
        "llamadas": [
            {
                "proveedor": str(f[0] or "desconocido"),
                "modelo": str(f[1] or ""),
                "nivel": str(f[2] or ""),
                "rol": str(f[3] or ""),
                "estado": str(f[4] or ""),
                "desde_cache": bool(f[5]),
                "es_respaldo": bool(f[6]),
                "tokens_entrada": int(f[7]),
                "tokens_salida": int(f[8]),
                "costo_usd": Decimal(str(f[9] or 0)),
            }
            for f in llamadas
        ],
        "analisis": analisis_items,
    }
