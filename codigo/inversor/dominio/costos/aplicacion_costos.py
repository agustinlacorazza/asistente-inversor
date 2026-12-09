"""Aplicación de costos de brokers a planes, compras del mes, proyecciones y marcas IA."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

from inversor.dominio.costos.calculo import (
    _a_dec,
    _arancel_efectivo,
    broker_mas_barato,
    costo_operacion,
    ida_y_vuelta,
)

_CIEN = Decimal("100")
_CENTAVO = Decimal("0.01")

_MAPA_CLASE_COSTO = {
    "mercado_amplio": "cedear",
    "tecnologia_ia": "cedear",
    "energia": "cedear",
    "refugio": "cedear",
    "cripto": "cedear",
    "acciones_ar": "acciones_ar",
    "bonos_usd": "bonos",
    "pesos": "letras",
}


def _q(valor: Decimal) -> Decimal:
    return valor.quantize(_CENTAVO, rounding=ROUND_HALF_EVEN)


def costos_grupos_para_planes(
    catalogo: dict[str, Any],
    perfil_brokers: dict[str, Any] | None,
    monto_orden_ars: Decimal | float | int,
    *,
    respaldo_por_operacion_pct: float = 0.6,
) -> tuple[dict[str, float], list[str]]:
    """Costos ida y vuelta para los 5 grupos de planes (`cedear`, `bonos_usd`, `pesos`, `acciones_ar`, `liquidez`)."""
    respaldo_iyv = 2.0 * respaldo_por_operacion_pct / 100.0
    grupos = {
        "cedear": respaldo_iyv,
        "bonos_usd": respaldo_iyv,
        "pesos": respaldo_iyv,
        "acciones_ar": respaldo_iyv,
        "liquidez": 0.0,
    }
    if not perfil_brokers or not perfil_brokers.get("seleccionados"):
        return grupos, []

    principal = perfil_brokers.get("principal") or perfil_brokers["seleccionados"][0]
    plan = (perfil_brokers.get("planes") or {}).get(principal, "estandar")
    propias = perfil_brokers.get("comisiones_propias") or ()
    avisos: list[str] = []

    for grupo, clase in (
        ("cedear", "cedear"),
        ("bonos_usd", "bonos"),
        ("pesos", "letras"),
        ("acciones_ar", "acciones_ar"),
    ):
        iyv = ida_y_vuelta(monto_orden_ars, principal, plan, clase, catalogo, comisiones_propias=propias)
        if iyv["fraccion"] is not None:
            grupos[grupo] = float(iyv["fraccion"])
        else:
            avisos.append(f"{grupo} ({principal}): sin comisión confirmada, se usa el genérico actual.")
    return grupos, avisos


def aplicar_costos_a_compras(
    lista_compras: list[dict[str, Any]],
    filas: list[dict[str, Any]],
    perfil_brokers: dict[str, Any] | None,
    catalogo: dict[str, Any],
    *,
    comisiones_propias: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Aplica desglose de comisiones, sugerencia más barata y regla de compra chica cara."""
    if not perfil_brokers or not perfil_brokers.get("seleccionados"):
        return {
            "compras_actualizadas": list(lista_compras),
            "costo_total_ars": Decimal("0"),
            "costo_pct_aporte": Decimal("0"),
            "ahorro_repartiendo_ars": Decimal("0"),
            "avisos": [],
        }

    elegidos = list(perfil_brokers["seleccionados"])
    principal = perfil_brokers.get("principal") or elegidos[0]
    planes_broker = dict(perfil_brokers.get("planes") or {})
    propias = tuple(
        comisiones_propias if comisiones_propias is not None else (perfil_brokers.get("comisiones_propias") or ())
    )
    evitar_chicas = bool(perfil_brokers.get("evitar_compras_chicas_caras", True))
    umbral_frac = (_a_dec(perfil_brokers.get("umbral_costo_alto_pct")) or Decimal("1.0")) / _CIEN
    repartir = bool(perfil_brokers.get("repartir_compras_por_costo", False))

    actualizadas = [dict(c) for c in lista_compras]
    avisos: list[str] = []

    if evitar_chicas:
        por_clase: dict[str, list[dict[str, Any]]] = {}
        for item in actualizadas:
            if item["ticker"] != "LIQUIDEZ" and float(item.get("monto") or 0) > 0:
                por_clase.setdefault(str(item.get("clase") or "cedear"), []).append(item)

        liq_item = next((c for c in actualizadas if c["ticker"] == "LIQUIDEZ"), None)
        for item in actualizadas:
            monto_item = _a_dec(item.get("monto")) or Decimal("0")
            if item["ticker"] == "LIQUIDEZ" or monto_item <= 0:
                continue
            clase_c = _MAPA_CLASE_COSTO.get(str(item.get("clase") or ""), "cedear")
            d = costo_operacion(
                monto_item,
                principal,
                planes_broker.get(principal, "estandar"),
                clase_c,
                "compra",
                catalogo,
                comisiones_propias=propias,
            )
            if d.total_fraccion is not None and d.total_fraccion > umbral_frac:
                hermanos = [h for h in por_clase.get(str(item.get("clase") or ""), []) if h["ticker"] != item["ticker"]]
                destino = max(hermanos, key=lambda h: float(h.get("monto") or 0), default=liq_item)
                pct_txt = f"{float(d.total_fraccion * 100):.1f}".replace(".", ",")
                if destino is not None:
                    destino["monto"] = float((_a_dec(destino.get("monto")) or Decimal("0")) + monto_item)
                    nombre_dest = "liquidez" if destino["ticker"] == "LIQUIDEZ" else destino["ticker"]
                    avisos.append(
                        f"No compramos {item['ticker']} este mes: con ARS {int(monto_item):,}, "
                        f"la comisión mínima se llevaría el {pct_txt}%. Esa plata fue a {nombre_dest}."
                    )
                item["cantidad"] = 0
                item["monto"] = 0.0
                item["nota"] = "Compra chica cara reasignada por umbral de comisión."

    costo_total = Decimal("0")
    ahorro_total = Decimal("0")
    aporte_total = sum((_a_dec(c.get("monto")) or Decimal("0") for c in actualizadas), Decimal("0"))

    for item in actualizadas:
        monto_item = _a_dec(item.get("monto")) or Decimal("0")
        if item["ticker"] == "LIQUIDEZ" or monto_item <= 0:
            continue
        clase_c = _MAPA_CLASE_COSTO.get(str(item.get("clase") or ""), "cedear")
        d_princ = costo_operacion(
            monto_item,
            principal,
            planes_broker.get(principal, "estandar"),
            clase_c,
            "compra",
            catalogo,
            comisiones_propias=propias,
        )
        mejor_b, d_mejor = broker_mas_barato(
            monto_item, elegidos, planes_broker, clase_c, "compra", catalogo, comisiones_propias=propias
        )
        elegido_b = mejor_b if (repartir and mejor_b is not None) else principal
        d_usado = d_mejor if (repartir and d_mejor is not None) else d_princ

        if d_usado.total_ars is not None:
            costo_total += d_usado.total_ars
        if (
            d_princ.total_ars is not None
            and d_mejor is not None
            and d_mejor.total_ars is not None
            and d_mejor.total_ars < d_princ.total_ars
        ):
            ahorro = _q(d_princ.total_ars - d_mejor.total_ars)
            ahorro_total += ahorro
            if not repartir and mejor_b and mejor_b != principal:
                nombre_b = ((catalogo.get("brokers") or {}).get(mejor_b) or {}).get("nombre") or mejor_b
                item["alternativa_broker"] = f"En {nombre_b} costaría ARS {ahorro} menos."

        item["broker"] = elegido_b
        item["costo_ars"] = str(d_usado.total_ars) if d_usado.total_ars is not None else None
        item["costo_fraccion"] = float(d_usado.total_fraccion) if d_usado.total_fraccion is not None else None

    pct_aporte = (costo_total / aporte_total * _CIEN) if aporte_total > 0 else Decimal("0")
    return {
        "compras_actualizadas": actualizadas,
        "costo_total_ars": _q(costo_total),
        "costo_pct_aporte": pct_aporte,
        "ahorro_repartiendo_ars": _q(ahorro_total),
        "avisos": avisos,
    }


def costo_proyeccion_mensual(
    aporte_ars: Decimal | float | int,
    pesos_por_clase: dict[str, float],
    catalogo: dict[str, Any],
    perfil_brokers: dict[str, Any] | None,
    *,
    comisiones_propias: Sequence[dict[str, Any]] = (),
    meses: int = 120,
) -> dict[str, Any]:
    """Calcula el costo acumulado de compras mensuales y custodia durante `meses` meses."""
    aporte = _a_dec(aporte_ars) or Decimal("0")
    if aporte <= 0 or not perfil_brokers or not perfil_brokers.get("seleccionados"):
        return {"total_10_anios_ars": Decimal("0"), "pct_aportado": Decimal("0")}

    principal = perfil_brokers.get("principal") or perfil_brokers["seleccionados"][0]
    plan = (perfil_brokers.get("planes") or {}).get(principal, "estandar")
    propias = tuple(comisiones_propias or perfil_brokers.get("comisiones_propias") or ())

    total_pesos = sum(max(0.0, float(v)) for v in pesos_por_clase.values()) or 1.0
    costo_mensual = Decimal("0")
    for clase_perfil, peso in pesos_por_clase.items():
        if peso <= 0 or clase_perfil == "liquidez":
            continue
        monto_clase = aporte * Decimal(str(peso)) / Decimal(str(total_pesos))
        clase_c = _MAPA_CLASE_COSTO.get(clase_perfil, "cedear")
        d = costo_operacion(monto_clase, principal, plan, clase_c, "compra", catalogo, comisiones_propias=propias)
        if d.total_ars is not None:
            costo_mensual += d.total_ars

    arancel_custodia, _, _ = _arancel_efectivo(catalogo, principal, plan, "custodia", propias)
    custodia_min = _a_dec(arancel_custodia.get("minimo_mensual_ars")) or Decimal("0")
    custodia_anual = (_a_dec(arancel_custodia.get("pct_anual")) or Decimal("0")) / _CIEN

    acumulado_compras = costo_mensual * Decimal(meses)
    acumulado_custodia = Decimal("0")
    capital = Decimal("0")
    for _ in range(meses):
        capital += aporte - costo_mensual
        cust = max(custodia_min, capital * custodia_anual / Decimal("12"))
        acumulado_custodia += cust
        capital = max(Decimal("0"), capital - cust)

    total = _q(acumulado_compras + acumulado_custodia)
    aportado_total = aporte * Decimal(meses)
    pct_ap = (total / aportado_total * _CIEN) if aportado_total > 0 else Decimal("0")
    return {"total_10_anios_ars": total, "pct_aportado": pct_ap}


def resumen_costos_para_ia(costos_ia: dict[str, Any] | None) -> dict[str, tuple[str, str, bool]]:
    """Genera marcas de costos (en %) y marcas privadas de brokers (`oculto_en_prompt=True`) para `ia.py`."""
    salida: dict[str, tuple[str, str, bool]] = {}
    if not costos_ia:
        return salida
    p3 = (costos_ia.get("plan_moderado_3m") or {}).get("ida_vuelta_pct")
    if p3 is not None:
        salida["costos.plan_moderado_3m.ida_vuelta_pct"] = (
            f"{str(round(float(p3), 2)).rstrip('0').rstrip('.').replace('.', ',')}%",
            "costo ida y vuelta estimado en plan moderado 3m",
            False,
        )
    ced = (costos_ia.get("cedear") or {}).get("ahorro_mas_barato_pct")
    if ced is not None:
        salida["costos.cedear.ahorro_mas_barato_pct"] = (
            f"{str(round(float(ced), 2)).rstrip('0').rstrip('.').replace('.', ',')} pp",
            "diferencia porcentual con el broker alternativo para CEDEAR",
            False,
        )
    if costos_ia.get("broker_principal"):
        salida["broker.principal"] = (
            str(costos_ia["broker_principal"]),
            "broker principal",
            True,
        )
    if costos_ia.get("broker_mas_barato_cedear"):
        salida["broker.mas_barato.cedear"] = (
            str(costos_ia["broker_mas_barato_cedear"]),
            "broker alternativo",
            True,
        )
    return salida
