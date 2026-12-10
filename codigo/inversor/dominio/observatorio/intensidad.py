"""Cálculo determinista de intensidad de noticias por eje (`15/02` §3)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any


def _campo(obj: Any, nombre: str, defecto: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(nombre, defecto)
    return getattr(obj, nombre, defecto)


def _norm_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parsear_iso(raw: Any) -> datetime | None:
    if not raw:
        return None
    if isinstance(raw, datetime):
        return _norm_utc(raw)
    try:
        return _norm_utc(datetime.fromisoformat(str(raw).replace("Z", "+00:00")))
    except ValueError:
        return None


def _fecha_doc_valida(doc: Mapping[str, Any], hasta_utc: datetime) -> datetime | None:
    obt = _parsear_iso(doc.get("obtenido"))
    if obt is not None and obt > hasta_utc:
        return None
    pub = _parsear_iso(doc.get("publicado")) or obt
    if pub is None or pub > hasta_utc:
        return None
    return pub


def _ids_ejes(ejes: Sequence[Any]) -> list[str]:
    salida: list[str] = []
    for e in ejes:
        eid = e if isinstance(e, str) else str(_campo(e, "id", "") or "")
        if eid and eid not in salida:
            salida.append(eid)
    return sorted(salida)


def calcular_intensidad(
    documentos: Sequence[Mapping[str, Any]],
    *,
    ejes: Sequence[Any],
    desde_dt: datetime,
    hasta_dt: datetime,
    observatorio_cfg: Any = None,
) -> dict[str, dict[str, Any]]:
    """Calcula intensidad por eje sin usar ningún documento posterior a `hasta_dt`."""
    desde_u = _norm_utc(desde_dt)
    hasta_u = _norm_utc(hasta_dt)
    lista_ejes = _ids_ejes(ejes)

    int_cfg = _campo(observatorio_cfg, "intensidad") if observatorio_cfg else None
    semanas_base = max(1, int(_campo(int_cfg, "semanas_base", 12) if int_cfg else 12))
    semanas_minimas = max(1, int(_campo(int_cfg, "semanas_minimas", 4) if int_cfg else 4))
    umbral_baja = float(_campo(int_cfg, "baja", 0.6) if int_cfg else 0.6)
    umbral_alta = float(_campo(int_cfg, "alta", 1.5) if int_cfg else 1.5)

    inicio_base = desde_u - timedelta(weeks=semanas_base)
    semanas_actual = max(1.0 / 7.0, (hasta_u - desde_u).total_seconds() / (7.0 * 86400.0))

    fechas_validas: list[datetime] = []
    por_eje_fechas: dict[str, list[datetime]] = {eid: [] for eid in lista_ejes}
    for doc in documentos:
        dt = _fecha_doc_valida(doc, hasta_u)
        if dt is None:
            continue
        fechas_validas.append(dt)
        vistas: set[str] = set()
        for ej in doc.get("ejes") or ():
            eid = str(ej.get("eje") if isinstance(ej, Mapping) else ej)
            if eid in por_eje_fechas and eid not in vistas:
                vistas.add(eid)
                por_eje_fechas[eid].append(dt)

    min_global = min((dt for dt in fechas_validas if dt < desde_u), default=None)
    if min_global is None:
        semanas_historia = 0
    else:
        dias_previos = max(0.0, (desde_u - max(min_global, inicio_base)).total_seconds() / 86400.0)
        semanas_historia = min(semanas_base, int(dias_previos // 7))

    salida: dict[str, dict[str, Any]] = {}
    for eid in lista_ejes:
        dts = por_eje_fechas[eid]
        actual = sum(1 for dt in dts if dt >= desde_u)
        previos = sum(1 for dt in dts if inicio_base <= dt < desde_u)
        tasa_actual = actual / semanas_actual
        if semanas_historia < semanas_minimas or previos == 0:
            salida[eid] = {
                "nivel": "sin_referencia",
                "actual": actual,
                "promedio_semanal": round(previos / max(1, semanas_historia), 4) if semanas_historia else None,
                "ratio": None,
            }
            continue

        prom_semanal = previos / float(semanas_historia)
        ratio = tasa_actual / prom_semanal
        if ratio < umbral_baja:
            nivel = "baja"
        elif ratio > umbral_alta:
            nivel = "alta"
        else:
            nivel = "normal"
        salida[eid] = {
            "nivel": nivel,
            "actual": actual,
            "promedio_semanal": round(prom_semanal, 4),
            "ratio": round(ratio, 4),
        }
    return salida
