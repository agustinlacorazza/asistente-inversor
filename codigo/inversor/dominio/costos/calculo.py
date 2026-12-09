"""Fórmulas puras en Decimal de comisiones, ida y vuelta y broker más barato."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

from inversor.dominio.costos.modelos import DesgloseCosto, ParteCosto
from inversor.nucleo.procedencia import Procedencia

_CIEN = Decimal("100")
_CENTAVO = Decimal("0.01")
_CERO = Decimal("0.00")


def _a_dec(valor: Any) -> Decimal | None:
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor))


def _q(valor: Decimal) -> Decimal:
    return valor.quantize(_CENTAVO, rounding=ROUND_HALF_EVEN)


def _fuente_proc(catalogo: dict[str, Any], clave_fuente: str, ref: str, metodo: str = "directo") -> Procedencia:
    f = (catalogo.get("fuentes") or {}).get(clave_fuente) or {}
    titulo = f.get("titulo") or clave_fuente
    url = f.get("url") or ""
    return Procedencia(fuente=titulo, referencia=f"{ref} ({url})" if url else ref, metodo=metodo)


def _desglose_sd(
    broker: str,
    plan: str,
    clase: str,
    lado: str,
    monto: Decimal,
    motivo: str,
    proc: Procedencia,
) -> DesgloseCosto:
    vacio = ParteCosto(valor_ars=None, fraccion=None, procedencia=proc)
    return DesgloseCosto(
        broker=broker,
        plan=plan,
        clase=clase,
        lado=lado,
        monto_ars=monto,
        comision=vacio,
        derechos=vacio,
        iva=vacio,
        total_ars=None,
        total_fraccion=None,
        minimo_actuo=False,
        incierto=False,
        motivo_sd=motivo,
    )


def _arancel_efectivo(
    catalogo: dict[str, Any],
    broker: str,
    plan: str,
    clase: str,
    comisiones_propias: Sequence[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Procedencia], str]:
    b_info = (catalogo.get("brokers") or {}).get(broker) or {}
    fuente_broker = str(b_info.get("fuente") or broker)
    plan_info = (b_info.get("planes") or {}).get(plan) or {}
    base = dict(plan_info.get(clase) or {})
    fuente_arancel = str(base.get("fuente") or fuente_broker)
    proc_defecto = _fuente_proc(catalogo, fuente_arancel, f"{broker}.{plan}.{clase}")
    procs: dict[str, Procedencia] = {k: proc_defecto for k in base}

    for item in comisiones_propias:
        if item.get("broker") == broker and item.get("plan") == plan and item.get("clase") == clase:
            campo = str(item["campo"])
            base[campo] = item.get("valor")
            desde = item.get("desde") or ""
            procs[campo] = Procedencia(
                fuente="Cargada por vos",
                referencia=f"Cargada por vos el {desde}" if desde else "Cargada por vos",
                metodo="comision_propia",
            )
    return base, procs, fuente_arancel


def costo_operacion(
    monto_ars: Decimal | float | int,
    broker: str,
    plan: str,
    clase: str,
    lado: str,
    catalogo: dict[str, Any],
    *,
    comisiones_propias: Sequence[dict[str, Any]] = (),
    monto_usd: Decimal | float | int | None = None,
    mep: Decimal | float | int | None = None,
) -> DesgloseCosto:
    """Calcula el desglose exacto en Decimal de comisión, derechos e IVA para una operación."""
    if monto_usd is not None:
        mep_dec = _a_dec(mep)
        usd_dec = _a_dec(monto_usd) or Decimal("0")
        if mep_dec is None or mep_dec <= 0:
            proc_mep = Procedencia(fuente="Tipo de cambio MEP", referencia="Sin cotización MEP", metodo="calculado")
            return _desglose_sd(
                broker,
                plan,
                clase,
                lado,
                Decimal("0"),
                "Sin cotización de dólar MEP para convertir el monto a pesos.",
                proc_mep,
            )
        monto = usd_dec * mep_dec
    else:
        monto = _a_dec(monto_ars) or Decimal("0")

    arancel, procs, _ = _arancel_efectivo(catalogo, broker, plan, clase, comisiones_propias)
    proc_com = procs.get("comision_pct") or Procedencia(fuente=broker, referencia=f"{broker}.{plan}.{clase}")

    if monto <= 0:
        cero = ParteCosto(valor_ars=_CERO, fraccion=_CERO, procedencia=proc_com)
        return DesgloseCosto(
            broker=broker,
            plan=plan,
            clase=clase,
            lado=lado,
            monto_ars=_CERO,
            comision=cero,
            derechos=cero,
            iva=cero,
            total_ars=_CERO,
            total_fraccion=_CERO,
            minimo_actuo=False,
            incierto=False,
        )

    mercado = catalogo.get("mercado") or {}
    iva_info = mercado.get("iva_pct") or {}
    iva_pct = _a_dec(iva_info.get("valor"))
    proc_iva = _fuente_proc(catalogo, str(iva_info.get("fuente") or "ley_iva"), "iva_pct")

    if clase == "fci":
        campo = "suscripcion_pct" if lado == "compra" else "rescate_pct"
        tasa = _a_dec(arancel.get(campo))
        if tasa is None:
            return _desglose_sd(broker, plan, clase, lado, monto, f"{broker}: falta {campo} de FCI.", proc_com)
        com_v = _q(monto * tasa / _CIEN)
        parte_com = ParteCosto(valor_ars=com_v, fraccion=com_v / monto, procedencia=procs.get(campo, proc_com))
        cero = ParteCosto(valor_ars=_CERO, fraccion=_CERO, procedencia=proc_com)
        return DesgloseCosto(
            broker=broker,
            plan=plan,
            clase=clase,
            lado=lado,
            monto_ars=monto,
            comision=parte_com,
            derechos=cero,
            iva=cero,
            total_ars=com_v,
            total_fraccion=com_v / monto,
            minimo_actuo=False,
            incierto=False,
        )

    if lado == "venta" and arancel.get("comision_pct_venta") is not None:
        com_pct = _a_dec(arancel.get("comision_pct_venta"))
        min_ars = _a_dec(
            arancel.get("minimo_ars_venta")
            if arancel.get("minimo_ars_venta") is not None
            else arancel.get("minimo_ars")
        )
        proc_com = procs.get("comision_pct_venta", proc_com)
    else:
        com_pct = _a_dec(arancel.get("comision_pct"))
        min_ars = _a_dec(arancel.get("minimo_ars"))

    if com_pct is None:
        return _desglose_sd(
            broker,
            plan,
            clase,
            lado,
            monto,
            f"{broker}: falta comisión de {clase} en el catálogo.",
            proc_com,
        )

    com_bruta = monto * com_pct / _CIEN
    minimo_actuo = bool(min_ars is not None and min_ars > com_bruta)
    com_val = _q(min_ars if minimo_actuo and min_ars is not None else com_bruta)

    incl_der = arancel.get("incluye_derechos")
    incierto = False
    clase_der = "bonos" if clase == "dolar_mep" else clase
    der_info = (mercado.get("derechos") or {}).get(clase_der) or {}
    proc_der = _fuente_proc(catalogo, str(der_info.get("fuente") or "byma_tarifas"), f"derechos.{clase_der}")

    if incl_der is True:
        der_val = _CERO
    else:
        if incl_der is None:
            incierto = True
        der_pct = _a_dec(der_info.get("pct"))
        if der_pct is None:
            return _desglose_sd(
                broker,
                plan,
                clase,
                lado,
                monto,
                f"Faltan derechos de mercado para {clase_der}.",
                proc_der,
            )
        der_val = _q(monto * der_pct / _CIEN)

    incl_iva = arancel.get("incluye_iva")
    if incl_iva is True:
        iva_val = _CERO
    else:
        if incl_iva is None:
            incierto = True
        if iva_pct is None:
            return _desglose_sd(broker, plan, clase, lado, monto, "Falta alícuota de IVA.", proc_iva)
        sobre_der_raw = (mercado.get("iva_sobre_derechos") or {}).get("valor")
        if sobre_der_raw is None:
            incierto = True
            sobre_der = True
        else:
            sobre_der = bool(sobre_der_raw)
        base_iva = com_val + (der_val if sobre_der else Decimal("0"))
        iva_val = _q(base_iva * iva_pct / _CIEN)

    total = _q(com_val + der_val + iva_val)
    return DesgloseCosto(
        broker=broker,
        plan=plan,
        clase=clase,
        lado=lado,
        monto_ars=monto,
        comision=ParteCosto(valor_ars=com_val, fraccion=com_val / monto, procedencia=proc_com),
        derechos=ParteCosto(valor_ars=der_val, fraccion=der_val / monto, procedencia=proc_der),
        iva=ParteCosto(valor_ars=iva_val, fraccion=iva_val / monto, procedencia=proc_iva),
        total_ars=total,
        total_fraccion=total / monto,
        minimo_actuo=minimo_actuo,
        incierto=incierto,
    )


def ida_y_vuelta(
    monto_ars: Decimal | float | int,
    broker: str,
    plan: str,
    clase: str,
    catalogo: dict[str, Any],
    *,
    comisiones_propias: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    """Costo de comprar y luego vender el mismo monto en el mismo broker y clase."""
    c = costo_operacion(monto_ars, broker, plan, clase, "compra", catalogo, comisiones_propias=comisiones_propias)
    v = costo_operacion(monto_ars, broker, plan, clase, "venta", catalogo, comisiones_propias=comisiones_propias)
    if c.total_ars is None or v.total_ars is None:
        return {
            "total_ars": None,
            "fraccion": None,
            "incierto": c.incierto or v.incierto,
            "motivo_sd": c.motivo_sd or v.motivo_sd,
            "compra": c,
            "venta": v,
        }
    total = _q(c.total_ars + v.total_ars)
    monto = _a_dec(monto_ars) or Decimal("1")
    return {
        "total_ars": total,
        "fraccion": total / monto if monto > 0 else Decimal("0"),
        "incierto": c.incierto or v.incierto,
        "motivo_sd": None,
        "compra": c,
        "venta": v,
    }


def broker_mas_barato(
    monto_ars: Decimal | float | int,
    brokers_elegidos: Sequence[str],
    planes_broker: dict[str, str],
    clase: str,
    lado: str,
    catalogo: dict[str, Any],
    *,
    comisiones_propias: Sequence[dict[str, Any]] = (),
) -> tuple[str | None, DesgloseCosto | None]:
    """Devuelve `(broker_id, desglose)` con menor `total_ars` entre los elegidos con dato disponible."""
    mejor_id: str | None = None
    mejor_desglose: DesgloseCosto | None = None
    for b in brokers_elegidos:
        plan = planes_broker.get(b, "estandar")
        d = costo_operacion(monto_ars, b, plan, clase, lado, catalogo, comisiones_propias=comisiones_propias)
        if d.total_ars is None:
            continue
        if mejor_desglose is None or mejor_desglose.total_ars is None or d.total_ars < mejor_desglose.total_ars:
            mejor_id = b
            mejor_desglose = d
    return mejor_id, mejor_desglose


def rendimiento_neto(bruto: Decimal | float | None, costo_fraccion: Decimal | float | None) -> dict[str, Any]:
    """Descuenta el costo (en fracción) conservando el rótulo explícito bruto/neto."""
    if bruto is None:
        return {"bruto": None, "neto": None, "costo_fraccion": None, "etiqueta": "s/d"}
    bruto_f = float(bruto)
    if costo_fraccion is None:
        return {"bruto": bruto_f, "neto": None, "costo_fraccion": None, "etiqueta": "bruto (neto s/d)"}
    costo_f = float(costo_fraccion)
    return {"bruto": bruto_f, "neto": bruto_f - costo_f, "costo_fraccion": costo_f, "etiqueta": "bruto / neto"}
