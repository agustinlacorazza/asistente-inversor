"""Cálculo puro de compras con modos de rebalanceo y costos por broker (`v4` §4.2)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, Decimal
from typing import Any

from inversor.dominio.cartera.asignacion import LIQUIDEZ, compras
from inversor.dominio.costos.aplicacion_costos import _MAPA_CLASE_COSTO
from inversor.dominio.costos.calculo import costo_operacion
from inversor.nucleo.dinero import cantidad_lotes

_CERO = Decimal("0")
_CIEN = Decimal("100")
_CENTAVO = Decimal("0.01")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(_CENTAVO, rounding=ROUND_HALF_EVEN)


def _fmt2(val: Decimal) -> str:
    return f"{_q2(val):.2f}"


def _evaluar_costos_lista(
    items: list[dict[str, Any]],
    clase_de_tk: dict[str, str],
    *,
    broker: str | None,
    plan: str,
    catalogo_costos: dict[str, Any] | None,
    comisiones_propias: Sequence[dict[str, Any]],
    tarifario: Sequence[dict[str, Any]] = (),
) -> tuple[Decimal | None, list[dict[str, Any]], list[str]]:
    if not broker or not catalogo_costos:
        return None, [], []  # sin broker o sin catálogo el costo es «s/d», nunca 0 (OG-4)

    total = _CERO
    desglose_lista: list[dict[str, Any]] = []
    falta_comision = False
    for it in items:
        tk = str(it["ticker"])
        if tk == LIQUIDEZ:
            continue
        monto_abs = abs(Decimal(it["monto"]))
        if monto_abs <= _CERO:
            continue
        clase_cartera = clase_de_tk.get(tk, "mercado_amplio")
        clase_costo = _MAPA_CLASE_COSTO.get(clase_cartera, "cedear")
        lado = str(it.get("lado") or "compra")
        desg = costo_operacion(
            monto_abs,
            broker,
            plan,
            clase_costo,
            lado,
            catalogo_costos,
            comisiones_propias=comisiones_propias,
            tarifario=tarifario,
        )
        if desg.total_ars is None:
            falta_comision = True
            desglose_lista.append(
                {
                    "ticker": tk,
                    "lado": lado,
                    "clase": clase_costo,
                    "monto": _fmt2(monto_abs),
                    "costo": None,
                }
            )
        else:
            total += desg.total_ars
            desglose_lista.append(
                {
                    "ticker": tk,
                    "lado": lado,
                    "clase": clase_costo,
                    "monto": _fmt2(monto_abs),
                    "costo": _fmt2(desg.total_ars),
                }
            )

    if falta_comision:
        avisos = [f"Cargá la comisión de {broker} en Mi cartera / Costos."]
        return None, desglose_lista, avisos
    return _q2(total), desglose_lista, []


def _armar_items_aislado(
    filas: list[dict[str, Any]],
    presupuesto_aporte: Decimal,
    precios: dict[str, Decimal],
    lotes: dict[str, int],
) -> tuple[list[dict[str, Any]], Decimal]:
    crudo, sin_asig = compras(filas, float(presupuesto_aporte), {k: float(v) for k, v in precios.items()}, lotes)
    salida: list[dict[str, Any]] = []
    for it in crudo:
        tk = str(it["ticker"])
        qty = it["cantidad"]
        px = precios.get(tk) if tk != LIQUIDEZ else None
        monto = Decimal(qty) * px if (qty is not None and px is not None) else Decimal(str(it["monto"]))
        salida.append(
            {
                "ticker": tk,
                "lado": "compra",
                "cantidad": qty,
                "precio": _fmt2(px) if px is not None else None,
                "monto": _fmt2(monto),
                "nota": str(it.get("nota") or ""),
            }
        )
    return salida, Decimal(str(sin_asig))


def _armar_items_rebalanceo(
    modo: str,
    filas: list[dict[str, Any]],
    aporte: Decimal,
    precios: dict[str, Decimal],
    lotes: dict[str, int],
    tenencias: Sequence[dict[str, Any]],
    umbral_rebalanceo_pp: float,
) -> tuple[list[dict[str, Any]], Decimal]:
    valor_por_tk: dict[str, Decimal] = {}
    cant_por_tk: dict[str, Decimal] = {}
    for t_row in tenencias:
        tk = str(t_row.get("ticker") or "").upper()
        if not tk:
            continue
        v_raw = t_row.get("valor_ars")
        q_raw = t_row.get("cantidad")
        if v_raw is not None:
            valor_por_tk[tk] = valor_por_tk.get(tk, _CERO) + max(_CERO, Decimal(str(v_raw)))
        if q_raw is not None:
            cant_por_tk[tk] = cant_por_tk.get(tk, _CERO) + max(_CERO, Decimal(str(q_raw)))

    total_actual = sum(valor_por_tk.values(), _CERO)
    if total_actual <= _CERO:
        return _armar_items_aislado(filas, aporte, precios, lotes)

    total_objetivo = total_actual + aporte
    umbral = Decimal(str(umbral_rebalanceo_pp))
    ventas: list[dict[str, Any]] = []
    caja_ventas = _CERO

    if modo == "rebalanceo_compra_venta":
        peso_por_tk = {str(f["ticker"]).upper(): Decimal(str(f["peso"])) for f in filas if f["ticker"] != LIQUIDEZ}
        ten_ordenadas = sorted(valor_por_tk.items(), key=lambda par: (-par[1], par[0]))
        for tk, val_act in ten_ordenadas:
            px = precios.get(tk)
            if px is None or px <= _CERO:
                continue
            w_obj_pct = peso_por_tk.get(tk, _CERO)
            w_act_pct = (val_act / total_actual) * _CIEN
            exceso_pp = w_act_pct - w_obj_pct
            if exceso_pp <= umbral:
                continue
            obj_val = total_objetivo * w_obj_pct / _CIEN
            excedente_ars = max(_CERO, val_act - obj_val)
            lote = max(1, int(lotes.get(tk, 1)))
            qty_max = int((cant_por_tk.get(tk, _CERO) / Decimal(lote)).to_integral_value(rounding=ROUND_DOWN)) * lote
            qty_vender = min(qty_max, cantidad_lotes(excedente_ars, px, lote=lote))
            if qty_vender > 0:
                monto_v = Decimal(qty_vender) * px
                caja_ventas += monto_v
                ventas.append(
                    {
                        "ticker": tk,
                        "lado": "venta",
                        "cantidad": -qty_vender,
                        "precio": _fmt2(px),
                        "monto": _fmt2(monto_v),
                        "nota": "Venta por rebalanceo sobre umbral",
                    }
                )

    liq_peso = sum((Decimal(str(f["peso"])) for f in filas if f["ticker"] == LIQUIDEZ), _CERO)
    objetivo_liq = total_objetivo * liq_peso / _CIEN
    caja_total = aporte + caja_ventas
    reserva_liq = min(caja_total, max(_CERO, objetivo_liq - valor_por_tk.get(LIQUIDEZ, _CERO)))
    caja_compras = max(_CERO, caja_total - reserva_liq)

    candidatos_compra: list[tuple[Decimal, int, str, Decimal, int]] = []
    for idx, f in enumerate(filas):
        tk = str(f["ticker"])
        if tk == LIQUIDEZ:
            continue
        px = precios.get(tk)
        if px is None or px <= _CERO:
            continue
        obj_val = total_objetivo * Decimal(str(f["peso"])) / _CIEN
        act_val = valor_por_tk.get(tk.upper(), _CERO)
        # Si fue vendido recién, restar venta
        v_rec = next((Decimal(v["monto"]) for v in ventas if v["ticker"] == tk.upper()), _CERO)
        faltante = obj_val - (act_val - v_rec)
        if faltante > _CERO:
            lote = max(1, int(lotes.get(tk, 1)))
            candidatos_compra.append((faltante, idx, tk, px, lote))

    candidatos_compra.sort(key=lambda item: (-item[0], item[1]))
    cant_compra: dict[str, int] = {item[2]: 0 for item in candidatos_compra}
    restante = caja_compras

    for faltante, _, tk, px, lote in candidatos_compra:
        deseado = min(faltante, restante)
        q = cantidad_lotes(deseado, px, lote=lote)
        if q > 0:
            cant_compra[tk] += q
            restante -= Decimal(q) * px

    # Repartir sobrante adicional en compras prioritarias si alcanza para 1 lote y falta >= 1/2 lote
    progreso = True
    while progreso:
        progreso = False
        for faltante, _, tk, px, lote in candidatos_compra:
            costo_lote = px * Decimal(lote)
            comprado = Decimal(cant_compra[tk]) * px
            queda_falta = faltante - comprado
            if costo_lote <= restante and queda_falta >= costo_lote / Decimal("2"):
                cant_compra[tk] += lote
                restante -= costo_lote
                progreso = True
                break

    salida = list(ventas)
    gastado_compras = _CERO
    for f in filas:
        tk = str(f["ticker"])
        if tk == LIQUIDEZ:
            continue
        if tk not in cant_compra:
            continue
        q = cant_compra[tk]
        px = precios[tk]
        m_item = Decimal(q) * px
        gastado_compras += m_item
        salida.append(
            {
                "ticker": tk,
                "lado": "compra",
                "cantidad": q,
                "precio": _fmt2(px),
                "monto": _fmt2(m_item),
                "nota": "" if q > 0 else "No alcanza para 1 unidad: acumúlalo para el mes que viene.",
            }
        )

    liq_final = max(_CERO, caja_total - gastado_compras)
    salida.append(
        {
            "ticker": LIQUIDEZ,
            "lado": "compra",
            "cantidad": None,
            "precio": None,
            "monto": _fmt2(liq_final),
            "nota": "",
        }
    )
    return salida, liq_final


def _prioridad_recorte(items: list[dict[str, Any]], peso_por_tk: dict[str, Decimal]) -> list[int]:
    indices = [
        i
        for i, it in enumerate(items)
        if it["ticker"] != LIQUIDEZ and it.get("lado") == "compra" and (it.get("cantidad") or 0) > 0
    ]
    indices.sort(key=lambda i: (peso_por_tk.get(str(items[i]["ticker"]), _CERO), i))
    return indices


def compras_con_modo(
    modo: str,
    filas: list[dict[str, Any]],
    aporte: Decimal | float | int | str,
    precios: dict[str, Any],
    *,
    lotes: dict[str, int] | None = None,
    tenencias: Sequence[dict[str, Any]] | None = None,
    broker: str | None = None,
    plan: str = "estandar",
    catalogo_costos: dict[str, Any] | None = None,
    comisiones_propias: Sequence[dict[str, Any]] = (),
    tarifario: Sequence[dict[str, Any]] = (),
    umbral_rebalanceo_pp: float = 5.0,
) -> dict[str, Any]:
    """Calcula compras/ventas en el modo elegido descontando costos reales sin dejar liquidez negativa."""
    aporte_dec = max(_CERO, Decimal(str(aporte)))
    precios_dec = {str(k): Decimal(str(v)) for k, v in precios.items() if v is not None and Decimal(str(v)) > _CERO}
    lotes_map = {str(k): max(1, int(v)) for k, v in (lotes or {}).items()}
    clase_de_tk = {str(f["ticker"]): str(f.get("clase") or "mercado_amplio") for f in filas}
    peso_por_tk = {str(f["ticker"]): Decimal(str(f.get("peso") or 0)) for f in filas}

    ten_lista = list(tenencias or ())
    if modo == "aislado" or not ten_lista:
        items, sin_asignar_ref = _armar_items_aislado(filas, aporte_dec, precios_dec, lotes_map)
    else:
        items, _ = _armar_items_rebalanceo(
            modo, filas, aporte_dec, precios_dec, lotes_map, ten_lista, umbral_rebalanceo_pp
        )
        sin_asignar_ref = _CERO

    costo_tot, desglose, avisos = _evaluar_costos_lista(
        items,
        clase_de_tk,
        broker=broker,
        plan=plan,
        catalogo_costos=catalogo_costos,
        comisiones_propias=comisiones_propias,
        tarifario=tarifario,
    )

    if costo_tot is not None and costo_tot > _CERO:
        for _ in range(30):
            ventas_tot = sum((Decimal(it["monto"]) for it in items if it.get("lado") == "venta"), _CERO)
            compras_tot = sum(
                (Decimal(it["monto"]) for it in items if it["ticker"] != LIQUIDEZ and it.get("lado") == "compra"),
                _CERO,
            )
            liq_neta = aporte_dec + ventas_tot - compras_tot - costo_tot
            if liq_neta >= _CERO:
                for it in items:
                    if it["ticker"] == LIQUIDEZ:
                        it["monto"] = _fmt2(liq_neta)
                break
            cands = _prioridad_recorte(items, peso_por_tk)
            if not cands:
                break
            idx_rec = cands[0]
            tk_rec = str(items[idx_rec]["ticker"])
            lote_rec = lotes_map.get(tk_rec, 1)
            q_act = int(items[idx_rec]["cantidad"] or 0)
            q_new = max(0, q_act - lote_rec)
            px_rec = precios_dec[tk_rec]
            items[idx_rec]["cantidad"] = q_new
            items[idx_rec]["monto"] = _fmt2(Decimal(q_new) * px_rec)
            if q_new == 0:
                items[idx_rec]["nota"] = "No alcanza descontando comisiones."
            costo_tot, desglose, avisos = _evaluar_costos_lista(
                items,
                clase_de_tk,
                broker=broker,
                plan=plan,
                catalogo_costos=catalogo_costos,
                comisiones_propias=comisiones_propias,
                tarifario=tarifario,
            )
            if costo_tot is None:
                break

    liq_item = next((it for it in items if it["ticker"] == LIQUIDEZ), None)
    liq_monto = Decimal(liq_item["monto"]) if liq_item is not None else _CERO
    return {
        "compras": items,
        "liquidez": _fmt2(liq_monto),
        "sin_asignar": _fmt2(sin_asignar_ref if not broker or not catalogo_costos else _CERO),
        "costo_total": _fmt2(costo_tot) if costo_tot is not None else None,
        "desglose_costos": desglose,
        "avisos": avisos,
    }
