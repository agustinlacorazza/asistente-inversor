"""Dominio puro de cartera real: valuación, desvíos, rebalanceo por flujo y resultados (`05` §9)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import Any

from inversor.dominio.cartera.asignacion import CLASES

CERO = Decimal("0")
CIEN = Decimal("100")
CENTAVO = Decimal("0.01")


@dataclass(frozen=True)
class PosicionValuada:
    """Tenencia valuada con procedencia explícita y pertenencia al universo."""

    id: int | None
    fecha: str
    broker: str
    ticker: str
    clase: str
    en_universo: bool
    cantidad: Decimal
    moneda: str
    precio_ars: Decimal | None
    valor_ars: Decimal | None
    valor_usd: Decimal | None
    fuente_precio: str
    fecha_precio: str | None
    metodo_precio: str
    motivo_sd: str | None = None


@dataclass(frozen=True)
class DesvioClase:
    """Peso actual, objetivo y desvío en puntos porcentuales de una clase."""

    clase: str
    nombre: str
    valor_ars: Decimal
    valor_usd: Decimal
    peso_actual_pct: Decimal
    peso_objetivo_pct: Decimal
    desvio_pp: Decimal


@dataclass(frozen=True)
class CompraSugeridaClase:
    """Sugerencia de compra o venta para una clase según el aporte mensual."""

    clase: str
    nombre: str
    valor_actual_usd: Decimal
    peso_actual_pct: Decimal
    peso_objetivo_pct: Decimal
    desvio_pp: Decimal
    compra_usd: Decimal
    compra_ars: Decimal
    venta_usd: Decimal
    venta_ars: Decimal
    costo_venta_ars: Decimal | None
    peso_final_pct: Decimal


def _a_decimal(valor: Any) -> Decimal | None:
    if valor is None or valor == "":
        return None
    d = Decimal(str(valor))
    if not d.is_finite():
        return None
    return d


def objetivos_por_clase_desde_perfil(perfil: dict[str, Any]) -> dict[str, Decimal]:
    """Calcula la fracción objetivo [0..1] por cada clase definida en `CLASES`."""
    crudos: dict[str, Decimal] = {c: CERO for c in CLASES}
    vehiculos = perfil.get("vehiculos") or {}
    for clase, tickers in vehiculos.items():
        if clase in crudos and isinstance(tickers, dict):
            crudos[clase] += sum((Decimal(str(p)) for p in tickers.values()), CERO)
    asig = perfil.get("asignacion") or {}
    for clase in ("bonos_usd", "pesos"):
        if clase in asig:
            crudos[clase] = Decimal(str(asig[clase]))
    total = sum(crudos.values(), CERO)
    if total <= CERO:
        return {c: CERO for c in CLASES}
    return {c: crudos[c] / total for c in CLASES}


def mapa_ticker_a_clase(perfil: dict[str, Any], universo: dict[str, Any] | None = None) -> dict[str, str]:
    """Construye {TICKER: clase} combinando vehículos del perfil y universo cerrado."""
    mapa: dict[str, str] = {}
    for clase, tickers in (perfil.get("vehiculos") or {}).items():
        if isinstance(tickers, dict):
            for t in tickers:
                mapa[str(t).upper()] = str(clase)
    if universo:
        for campo, clase in (
            ("bonos", "bonos_usd"),
            ("bonos_usd", "bonos_usd"),
            ("letras", "pesos"),
            ("letras_pesos", "pesos"),
        ):
            for item in universo.get(campo) or ():
                tk = str(item.get("ticker") if isinstance(item, dict) else item).upper()
                if tk:
                    mapa.setdefault(tk, clase)
        for item in universo.get("cedears") or universo.get("renta_variable") or ():
            if isinstance(item, dict) and item.get("ticker"):
                tk = str(item["ticker"]).upper()
                mapa.setdefault(tk, str(item.get("clase") or "mercado_amplio"))
    for pref_bono in ("AL30", "GD30", "GD35", "GD29", "AL35", "AE38"):
        mapa.setdefault(pref_bono, "bonos_usd")
    mapa.setdefault("ARS", "pesos")
    mapa.setdefault("LIQUIDEZ", "pesos")
    return mapa


def valuar_tenencias(
    tenencias: list[dict[str, Any]],
    precios_ars_por_ticker: dict[str, tuple[Decimal, str | None, str]],
    ticker_a_clase: dict[str, str],
    objetivos_frac: dict[str, Decimal],
    ccl_ars: Decimal | None,
) -> tuple[list[PosicionValuada], list[DesvioClase], Decimal, Decimal]:
    """Valúa tenencias reales con procedencia y calcula desvío por clase (`05` §9)."""
    posiciones: list[PosicionValuada] = []
    usd_por_clase: dict[str, Decimal] = {c: CERO for c in CLASES}
    ars_por_clase: dict[str, Decimal] = {c: CERO for c in CLASES}

    for fila in tenencias:
        ticker = str(fila.get("ticker") or "").strip().upper()
        moneda = str(fila.get("moneda") or "ARS").strip().upper()
        cantidad = _a_decimal(fila.get("cantidad")) or CERO
        en_universo = ticker in ticker_a_clase
        clase = ticker_a_clase.get(ticker, "fuera_universo")

        precio_ars: Decimal | None = None
        valor_ars: Decimal | None = None
        valor_usd: Decimal | None = None
        fuente_precio = "s/d"
        fecha_precio: str | None = None
        metodo_precio = "copia_local"
        motivo_sd: str | None = None

        if ticker == "ARS" and moneda == "ARS":
            precio_ars = Decimal("1")
            valor_ars = cantidad.quantize(CENTAVO, rounding=ROUND_HALF_UP)
            fuente_precio = "moneda_local"
            metodo_precio = "directo"
        elif ticker == "USD" and moneda == "USD":
            valor_usd = cantidad.quantize(CENTAVO, rounding=ROUND_HALF_UP)
            fuente_precio = "moneda_local"
            metodo_precio = "directo"
            if ccl_ars is not None and ccl_ars > CERO:
                precio_ars = ccl_ars
                valor_ars = (valor_usd * ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
        elif ticker in precios_ars_por_ticker:
            p_base, f_base, src_base = precios_ars_por_ticker[ticker]
            if moneda == "USD":
                # En base local algunas series (ej. SPY/ETF) cotizan en USD si son internacionales
                # y otras en ARS. Asumimos precio en USD si el ticker está marcado en USD y p_base < 5000 o explícito;
                # preferimos usar CCL cuando el precio registrado esté en ARS o precio_promedio en USD.
                valor_usd = (cantidad * p_base).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                if ccl_ars is not None and ccl_ars > CERO:
                    precio_ars = (p_base * ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                    valor_ars = (valor_usd * ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                fuente_precio = src_base
                fecha_precio = f_base
                metodo_precio = "directo"
            else:
                precio_ars = p_base
                valor_ars = (cantidad * precio_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                fuente_precio = src_base
                fecha_precio = f_base
                metodo_precio = "directo"
        else:
            p_prom = _a_decimal(fila.get("precio_promedio"))
            if p_prom is not None and p_prom > CERO:
                fuente_precio = "usuario"
                fecha_precio = str(fila.get("fecha") or "") or None
                metodo_precio = "usuario"
                if moneda == "USD":
                    valor_usd = (cantidad * p_prom).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                    if ccl_ars is not None and ccl_ars > CERO:
                        precio_ars = (p_prom * ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                        valor_ars = (valor_usd * ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                else:
                    precio_ars = p_prom
                    valor_ars = (cantidad * precio_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
            else:
                motivo_sd = "Sin precio de mercado ni precio promedio cargado"

        if valor_usd is None and valor_ars is not None and ccl_ars is not None and ccl_ars > CERO:
            valor_usd = (valor_ars / ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP)
        if not en_universo:
            motivo_sd = motivo_sd or "Instrumento fuera del universo: sin análisis"

        pos = PosicionValuada(
            id=int(fila["id"]) if fila.get("id") is not None else None,
            fecha=str(fila.get("fecha") or ""),
            broker=str(fila.get("broker") or ""),
            ticker=ticker,
            clase=clase,
            en_universo=en_universo,
            cantidad=cantidad,
            moneda=moneda,
            precio_ars=precio_ars,
            valor_ars=valor_ars,
            valor_usd=valor_usd,
            fuente_precio=fuente_precio,
            fecha_precio=fecha_precio,
            metodo_precio=metodo_precio,
            motivo_sd=motivo_sd,
        )
        posiciones.append(pos)
        if en_universo and clase in usd_por_clase and valor_usd is not None and valor_ars is not None:
            usd_por_clase[clase] += valor_usd
            ars_por_clase[clase] += valor_ars

    total_usd = sum(usd_por_clase.values(), CERO)
    total_ars = sum(ars_por_clase.values(), CERO)
    desvios: list[DesvioClase] = []
    for clase, nombre in CLASES.items():
        v_usd = usd_por_clase[clase]
        v_ars = ars_por_clase[clase]
        p_act = (v_usd / total_usd * CIEN) if total_usd > CERO else CERO
        p_obj = objetivos_frac.get(clase, CERO) * CIEN
        desvios.append(
            DesvioClase(
                clase=clase,
                nombre=nombre,
                valor_ars=v_ars.quantize(CENTAVO, rounding=ROUND_HALF_UP),
                valor_usd=v_usd.quantize(CENTAVO, rounding=ROUND_HALF_UP),
                peso_actual_pct=p_act.quantize(CENTAVO, rounding=ROUND_HALF_UP),
                peso_objetivo_pct=p_obj.quantize(CENTAVO, rounding=ROUND_HALF_UP),
                desvio_pp=(p_act - p_obj).quantize(CENTAVO, rounding=ROUND_HALF_UP),
            )
        )
    return posiciones, desvios, total_ars, total_usd


def rebalancear_con_flujo(
    valor_por_clase_usd: dict[str, Decimal],
    objetivos_frac: dict[str, Decimal],
    aporte_usd: Decimal,
    ccl_ars: Decimal,
    *,
    permitir_ventas: bool = False,
    comision_venta_frac: Decimal = Decimal("0.005"),
) -> list[CompraSugeridaClase]:
    """Rebalancea comprando solo lo subponderado; si `permitir_ventas=True`, también sugiere ventas.

    Garantía matemática con `permitir_ventas=False`:
    Sea `T = sum(valor_por_clase_usd) + aporte_usd`. El déficit de cada clase `c` es
    `d_c = max(0, w_c * T - V_c)`. Dado que `sum(d_c) >= sum(w_c * T - V_c) = aporte_usd`,
    la asignación proporcional `compra_c = aporte_usd * (d_c / sum(d_k))` cumple:
    1. `0 <= compra_c <= d_c`.
    2. Ninguna clase que ya estaba por encima del objetivo (`V_c / V_0 > w_c`) aumenta su desvío.
    3. `sum(compra_c) <= aporte_usd` (con redondeo hacia abajo al centavo).
    """
    clases_ord = list(CLASES.keys())
    v_actual = {c: max(CERO, Decimal(str(valor_por_clase_usd.get(c, CERO)))) for c in clases_ord}
    total_inicial = sum(v_actual.values(), CERO)
    aporte = max(CERO, Decimal(str(aporte_usd)))
    total_final = total_inicial + aporte

    ventas: dict[str, Decimal] = {c: CERO for c in clases_ord}
    compras: dict[str, Decimal] = {c: CERO for c in clases_ord}

    if total_final > CERO and aporte > CERO:
        if permitir_ventas:
            excedentes = {c: max(CERO, v_actual[c] - objetivos_frac.get(c, CERO) * total_final) for c in clases_ord}
            for c in clases_ord:
                ventas[c] = excedentes[c].quantize(CENTAVO, rounding=ROUND_DOWN)
            caja_disponible = aporte + sum(ventas.values(), CERO)
            base_post_venta = {c: v_actual[c] - ventas[c] for c in clases_ord}
            deficits = {
                c: max(CERO, objetivos_frac.get(c, CERO) * total_final - base_post_venta[c]) for c in clases_ord
            }
            suma_def = sum(deficits.values(), CERO)
            if suma_def > CERO:
                for c in clases_ord:
                    bruto = (caja_disponible * deficits[c] / suma_def).quantize(CENTAVO, rounding=ROUND_DOWN)
                    compras[c] = bruto
        else:
            deficits = {c: max(CERO, objetivos_frac.get(c, CERO) * total_final - v_actual[c]) for c in clases_ord}
            suma_def = sum(deficits.values(), CERO)
            if suma_def > CERO:
                for c in clases_ord:
                    if deficits[c] > CERO:
                        sugerida = (aporte * deficits[c] / suma_def).quantize(CENTAVO, rounding=ROUND_DOWN)
                        compras[c] = min(deficits[c], sugerida)

    salida: list[CompraSugeridaClase] = []
    for c in clases_ord:
        v_act = v_actual[c]
        comp = compras[c]
        vent = ventas[c]
        p_act = (v_act / total_inicial * CIEN) if total_inicial > CERO else CERO
        p_obj = objetivos_frac.get(c, CERO) * CIEN
        v_fin = v_act + comp - vent
        denom_fin = total_inicial + sum(compras.values(), CERO) - sum(ventas.values(), CERO)
        p_fin = (v_fin / denom_fin * CIEN) if denom_fin > CERO else CERO
        costo_v = (
            (vent * ccl_ars * comision_venta_frac).quantize(CENTAVO, rounding=ROUND_HALF_UP) if vent > CERO else None
        )
        salida.append(
            CompraSugeridaClase(
                clase=c,
                nombre=CLASES[c],
                valor_actual_usd=v_act.quantize(CENTAVO, rounding=ROUND_HALF_UP),
                peso_actual_pct=p_act.quantize(CENTAVO, rounding=ROUND_HALF_UP),
                peso_objetivo_pct=p_obj.quantize(CENTAVO, rounding=ROUND_HALF_UP),
                desvio_pp=(p_act - p_obj).quantize(CENTAVO, rounding=ROUND_HALF_UP),
                compra_usd=comp,
                compra_ars=(comp * ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP),
                venta_usd=vent,
                venta_ars=(vent * ccl_ars).quantize(CENTAVO, rounding=ROUND_HALF_UP),
                costo_venta_ars=costo_v,
                peso_final_pct=p_fin.quantize(CENTAVO, rounding=ROUND_HALF_UP),
            )
        )
    return salida
