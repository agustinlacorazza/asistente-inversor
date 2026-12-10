"""Agenda económica determinista a partir de `agenda.json` y vencimientos de `bonos.json` (`15/01` §9)."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

from inversor.dominio.renta_fija.flujos import flujos

_PATRON_URL = re.compile(r"https://[^\s)>\"]+")


def _campo(obj: Any, nombre: str, defecto: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(nombre, defecto)
    return getattr(obj, nombre, defecto)


def _a_fecha(valor: Any) -> date:
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(str(valor)[:10])


def _url_referencia_bonos(bonos_datos: Mapping[str, Any]) -> str:
    crudo = str(bonos_datos.get("_fuente") or "")
    m = _PATRON_URL.search(crudo)
    return m.group(0) if m else "s/d"


def construir_agenda(
    desde: date,
    hasta: date,
    *,
    eventos_config: Sequence[Any] = (),
    bonos_datos: Mapping[str, Any] | None = None,
    eje: str | None = None,
) -> list[dict[str, Any]]:
    """Combina eventos oficiales de configuración con pagos de bonos en `[desde, hasta]`, ordenados."""
    if hasta < desde:
        return []

    salida: list[dict[str, Any]] = []
    for ev in eventos_config:
        f_ev = _a_fecha(_campo(ev, "fecha"))
        if not (desde <= f_ev <= hasta):
            continue
        eje_ev = str(_campo(ev, "eje"))
        if eje and eje_ev != eje:
            continue
        salida.append(
            {
                "fecha": f_ev.isoformat(),
                "tipo": str(_campo(ev, "tipo")),
                "titulo": str(_campo(ev, "titulo")),
                "eje": eje_ev,
                "fuente": str(_campo(ev, "fuente")),
                "referencia": str(_campo(ev, "referencia")),
            }
        )

    if bonos_datos and (eje is None or eje == "AR-DEU"):
        ref_bonos = _url_referencia_bonos(bonos_datos)
        bonos_map = bonos_datos.get("bonos") or {}
        por_fecha: dict[date, list[str]] = {}
        for ticker in sorted(bonos_map):
            try:
                cronograma = flujos(ticker, bonos_datos)
            except (KeyError, ValueError):
                continue
            for item in cronograma:
                f_pago = item["fecha"]
                if desde <= f_pago <= hasta and (item.get("interes", 0.0) > 0 or item.get("capital", 0.0) > 0):
                    por_fecha.setdefault(f_pago, []).append(ticker)

        for f_pago in sorted(por_fecha):
            tickers = por_fecha[f_pago]
            muestra = ", ".join(tickers[:4]) + (f" (+{len(tickers) - 4})" if len(tickers) > 4 else "")
            salida.append(
                {
                    "fecha": f_pago.isoformat(),
                    "tipo": "pago_bono",
                    "titulo": f"Pago de renta/amortización bonos ({muestra})",
                    "eje": "AR-DEU",
                    "fuente": "bonos.json (prospecto)",
                    "referencia": ref_bonos,
                }
            )

    salida.sort(key=lambda item: (item["fecha"], item["eje"], item["tipo"], item["titulo"]))
    return salida
