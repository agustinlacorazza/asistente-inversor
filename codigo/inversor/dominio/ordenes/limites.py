"""Límites operativos y tolerancia de precio para órdenes en horario de Buenos Aires (`v4` §4.4)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Iterable, Literal, Mapping
from zoneinfo import ZoneInfo

ZONA_BA = ZoneInfo("America/Argentina/Buenos_Aires")

ORDENES_CONFIRMADAS = frozenset({"confirmada", "enviada", "aceptada", "ejecutada", "ejecutada_manual"})


@dataclass(frozen=True, slots=True)
class ResultadoValidacionOrden:
    ok: bool
    codigo: str | None = None
    mensaje: str | None = None


def _a_ba(momento: datetime | str) -> datetime:
    if isinstance(momento, str):
        txt = momento.strip()
        if txt.endswith("Z"):
            txt = txt[:-1] + "+00:00"
        dt = datetime.fromisoformat(txt)
    else:
        dt = momento
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ZONA_BA)


def gasto_mensual_ba(
    ordenes_mes: Iterable[Mapping[str, Any]],
    *,
    ahora_utc: datetime,
) -> Decimal:
    """Suma montos ARS de órdenes confirmadas/ejecutadas dentro del mes calendario de Buenos Aires."""
    ref_ba = _a_ba(ahora_utc)
    total = Decimal("0")
    for item in ordenes_mes:
        if str(item.get("estado") or "") not in ORDENES_CONFIRMADAS:
            continue
        mom_raw = item.get("momento")
        if not mom_raw:
            continue
        try:
            dt_ba = _a_ba(mom_raw)
        except ValueError:
            continue
        if dt_ba.year == ref_ba.year and dt_ba.month == ref_ba.month:
            total += Decimal(str(item.get("monto_ars") or "0"))
    return total


def validar_tolerancia(
    lado: Literal["compra", "venta"],
    precio_limite: Decimal,
    precio_referencia: Decimal,
    tolerancia_pct: Decimal,
) -> bool:
    """Verifica el desvío del precio límite respecto del precio de referencia en compra o venta."""
    if precio_limite <= Decimal("0") or precio_referencia <= Decimal("0") or tolerancia_pct < Decimal("0"):
        return False
    factor = tolerancia_pct / Decimal("100")
    if lado == "compra":
        return precio_limite <= precio_referencia * (Decimal("1") + factor)
    return precio_limite >= precio_referencia * (Decimal("1") - factor)


def validar_orden(
    *,
    monto_ars: Decimal,
    lado: Literal["compra", "venta"],
    precio_limite: Decimal,
    precio_referencia: Decimal,
    topes: Mapping[str, Any] | None,
    ordenes_mes: Iterable[Mapping[str, Any]],
    ahora_utc: datetime,
) -> ResultadoValidacionOrden:
    """Valida topes por orden, tope mensual calendario BA y tolerancia de precio."""
    if not topes:
        return ResultadoValidacionOrden(
            ok=False,
            codigo="sin_topes",
            mensaje="Definí tus topes en Configuración / Perfil antes de confirmar órdenes.",
        )

    tol_raw = topes.get("tolerancia_max_pct")
    max_orden_raw = topes.get("max_por_orden_ars")
    max_mes_raw = topes.get("max_mensual_ars")
    if tol_raw is None or max_orden_raw is None or max_mes_raw is None:
        return ResultadoValidacionOrden(
            ok=False,
            codigo="sin_topes",
            mensaje="Definí tus topes en Configuración / Perfil antes de confirmar órdenes.",
        )

    tol_pct = Decimal(str(tol_raw))
    max_orden = Decimal(str(max_orden_raw))
    max_mes = Decimal(str(max_mes_raw))

    if precio_limite <= Decimal("0") or precio_referencia <= Decimal("0"):
        return ResultadoValidacionOrden(
            ok=False,
            codigo="desvio_precio",
            mensaje="El precio límite y el de referencia deben ser mayores a cero.",
        )

    if not validar_tolerancia(lado, precio_limite, precio_referencia, tol_pct):
        return ResultadoValidacionOrden(
            ok=False,
            codigo="desvio_precio",
            mensaje=f"El precio límite supera la tolerancia permitida de {tol_pct}%.",
        )

    if monto_ars > max_orden:
        return ResultadoValidacionOrden(
            ok=False,
            codigo="max_por_orden",
            mensaje=f"El monto ($ {monto_ars:,.2f}) supera el tope por orden ($ {max_orden:,.2f}).",
        )

    usado = gasto_mensual_ba(ordenes_mes, ahora_utc=ahora_utc)
    if usado + monto_ars > max_mes:
        return ResultadoValidacionOrden(
            ok=False,
            codigo="max_mensual",
            mensaje=f"Con esta orden ($ {usado + monto_ars:,.2f}) superás el tope mensual ($ {max_mes:,.2f}).",
        )

    return ResultadoValidacionOrden(ok=True)
