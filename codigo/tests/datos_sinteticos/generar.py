"""Generador determinista de una base SQLite sintética (15 años de datos, sin red ni datos reales)."""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

from inversor.adaptadores.base import conexion as db_conexion
from inversor.adaptadores.base import repositorios as db
from inversor.config.carga import config as cargar_config
from inversor.dominio.renta_fija import flujos as rf_flujos
from inversor.dominio.renta_fija import rendimiento as rf_rendimiento
from inversor.nucleo.fechas import sumar_meses

FECHA_REFERENCIA = date(2026, 12, 8)
ANIOS_HISTORIA = 15
SEMILLA_DEFECTO = 20261208


def _feriados_md(bonos_cfg: dict) -> set[str]:
    return set(bonos_cfg.get("feriados_fijos", []))


def _dias_habiles(desde: date, hasta: date, feriados_md: set[str]) -> list[date]:
    dias: list[date] = []
    actual = desde
    while actual <= hasta:
        if actual.weekday() < 5 and f"{actual:%m-%d}" not in feriados_md:
            dias.append(actual)
        actual += timedelta(days=1)
    return dias


def _caminata(
    dias: list[date],
    inicio: float,
    mu_anual: float,
    vol_anual: float,
    azar: random.Random,
    factor_comun: list[float] | None = None,
    beta: float = 0.0,
) -> list[tuple[date, float]]:
    dt = 1.0 / 252.0
    deriva = (mu_anual - 0.5 * vol_anual * vol_anual) * dt
    raiz_dt = math.sqrt(dt)
    precio = float(inicio)
    salida = [(dias[0], round(precio, 6))]
    for idx in range(1, len(dias)):
        z_propio = azar.gauss(0.0, 1.0)
        z_comun = factor_comun[idx] if factor_comun is not None else 0.0
        choque = beta * z_comun + math.sqrt(max(0.0, 1.0 - beta * beta)) * z_propio
        precio = max(0.01, precio * math.exp(deriva + vol_anual * raiz_dt * choque))
        salida.append((dias[idx], round(precio, 6)))
    return salida


def _mensuales(desde: date, hasta: date, base_val: float, amplitud: float, fase: float) -> list[tuple[date, float]]:
    puntos: list[tuple[date, float]] = []
    anio, mes = desde.year, desde.month
    idx = 0
    while date(anio, mes, 1) <= hasta:
        ultimo = sumar_meses(date(anio, mes, 1), 1) - timedelta(days=1)
        if ultimo <= hasta:
            valor = max(0.1, base_val + amplitud * math.sin(idx / 5.0 + fase))
            puntos.append((ultimo, round(valor, 4)))
        idx += 1
        mes += 1
        if mes > 12:
            mes = 1
            anio += 1
    return puntos


def crear_base_sintetica(ruta: str | object = ":memory:", semilla: int = SEMILLA_DEFECTO, hoy: date | None = None):
    """Genera una base SQLite determinista con ~15 años de datos y las fotos actuales."""
    hoy = hoy or FECHA_REFERENCIA
    azar = random.Random(semilla)
    universo = cargar_config("universo")
    bonos_cfg = cargar_config("bonos")
    feriados_md = _feriados_md(bonos_cfg)
    desde = date(hoy.year - ANIOS_HISTORIA, hoy.month, min(hoy.day, 28))
    dias = _dias_habiles(desde, hoy, feriados_md)
    if dias[-1] != hoy:
        dias.append(hoy)

    # Factores comunes para mantener correlaciones realistas entre clases globales y locales
    factor_global = [azar.gauss(0.0, 1.0) for _ in dias]
    factor_arg = [azar.gauss(0.0, 1.0) for _ in dias]

    base = db_conexion.abrir(ruta)
    clase_params = {
        "Mercado amplio": (0.10, 0.16, 0.85, 100.0),
        "Tecnología e IA": (0.14, 0.24, 0.80, 120.0),
        "Líderes de IA": (0.15, 0.28, 0.72, 140.0),
        "Energía": (0.07, 0.22, 0.55, 75.0),
        "Otros sectores": (0.08, 0.17, 0.75, 90.0),
        "Internacional": (0.07, 0.18, 0.70, 65.0),
        "Refugio y cripto": (0.08, 0.20, 0.25, 180.0),
    }

    series_rv: dict[str, list[tuple[date, float]]] = {}
    for idx, (ticker, (_nombre, tema)) in enumerate(universo["renta_variable"].items()):
        mu, vol, beta, p0 = clase_params.get(tema, (0.08, 0.18, 0.65, 100.0))
        if ticker == "IBIT":
            mu, vol, beta, p0 = 0.18, 0.55, 0.30, 50.0
        elif ticker == "GLD":
            mu, vol, beta, p0 = 0.06, 0.14, 0.10, 180.0
        serie = _caminata(dias, p0 + idx * 1.5, mu, vol, azar, factor_global, beta)
        # Incluir un split sintético 4:1 antiguo en un ticker (sin caer en ventana de 30 días de calidad)
        if ticker == "MSFT" and len(serie) > 400:
            corte = len(serie) // 2
            serie = [(d, round(p * 4.0, 6)) if i < corte else (d, p) for i, (d, p) in enumerate(serie)]
        series_rv[ticker] = serie
        db.guardar_serie(base, f"px:{ticker}", serie, "sintetico")

    # Indicadores internacionales
    indicadores_base = {
        "CL=F": (72.0, 0.02, 0.28, 0.20),
        "BZ=F": (76.0, 0.02, 0.27, 0.20),
        "^IRX": (4.2, 0.0, 0.08, 0.0),
        "^FVX": (4.1, 0.0, 0.09, 0.0),
        "^TNX": (4.3, 0.0, 0.10, 0.0),
        "DX-Y.NYB": (102.0, 0.0, 0.07, -0.20),
        "^VIX": (18.5, 0.0, 0.35, -0.55),
        "ARGT": (62.0, 0.08, 0.26, 0.45),
        "EMB": (90.0, 0.04, 0.10, 0.40),
        "EFA": (72.0, 0.06, 0.16, 0.75),
        "BTC-USD": (45000.0, 0.18, 0.55, 0.30),
    }
    for simbolo, (p0, mu, vol, beta) in indicadores_base.items():
        serie = _caminata(dias, p0, mu, vol, azar, factor_global, beta)
        # Incluir un salto falso aislado de una sola rueda antiguo (prueba de filtro sin_picos)
        if simbolo == "ARGT" and len(serie) > 300:
            k = len(serie) - 200
            d_k, v_k = serie[k]
            serie[k] = (d_k, round(v_k * 1.45, 6))
        db.guardar_serie(base, f"px:{simbolo}", serie, "sintetico")

    # Dólares CCL, MEP y Oficial + bandas BCRA
    ccl = _caminata(dias, 120.0, 0.17, 0.14, azar, factor_arg, -0.35)
    mep = [(d, round(v * 0.965, 4)) for d, v in ccl]
    oficial = [(d, round(v * 0.88, 4)) for d, v in ccl]
    db.guardar_serie(base, "dolar:ccl", ccl, "sintetico")
    db.guardar_serie(base, "dolar:mep", mep, "sintetico")
    db.guardar_serie(base, "dolar:oficial", oficial, "sintetico")

    ultimo_of = oficial[-1][1]
    banda_inf = [(d, round(v * 0.85, 4)) for d, v in oficial]
    banda_sup = [(d, round(v * 1.32, 4)) for d, v in oficial]
    # Asegurar techo futuro > CCL actual para evitar tasa de devaluación negativa extrema
    banda_sup[-1] = (banda_sup[-1][0], round(max(banda_sup[-1][1], ccl[-1][1] * 1.18, ultimo_of * 1.35), 4))
    db.guardar_serie(base, "bcra:banda_inferior", banda_inf, "sintetico")
    db.guardar_serie(base, "bcra:banda_superior", banda_sup, "sintetico")

    riesgo_pais = _caminata(dias, 850.0, -0.01, 0.22, azar, factor_arg, -0.45)
    db.guardar_serie(base, "riesgo_pais", riesgo_pais, "sintetico")

    reservas = _caminata(dias, 32000.0, 0.02, 0.12, azar, factor_arg, 0.30)
    badlar = _caminata(dias, 34.0, -0.02, 0.10, azar)
    tamar = [(d, round(v + 1.5, 4)) for d, v in badlar]
    plazo_fijo_s = [(d, round(max(10.0, v - 2.0), 4)) for d, v in badlar]
    base_mon = _caminata(dias, 18000000.0, 0.18, 0.08, azar)
    db.guardar_serie(base, "bcra:reservas", reservas, "sintetico")
    db.guardar_serie(base, "bcra:badlar", badlar, "sintetico")
    db.guardar_serie(base, "bcra:tamar", tamar, "sintetico")
    db.guardar_serie(base, "bcra:plazo_fijo", plazo_fijo_s, "sintetico")
    db.guardar_serie(base, "bcra:base_monetaria", base_mon, "sintetico")

    # Series mensuales BCRA (inflación y REM) + serie trampa para rezago (E4/E5)
    db.guardar_serie(base, "bcra:inflacion_mensual", _mensuales(desde, hoy, 2.3, 0.5, 0.2), "sintetico")
    db.guardar_serie(base, "bcra:inflacion_anual", _mensuales(desde, hoy, 33.0, 6.0, 0.4), "sintetico")
    db.guardar_serie(base, "bcra:rem_12m", _mensuales(desde, hoy, 23.0, 3.0, 0.6), "sintetico")
    db.guardar_serie(base, "bcra:trampa_rezago", _mensuales(desde, hoy, 2.5, 0.4, 1.0), "sintetico")

    # Acciones argentinas (en pesos y ADR)
    for idx, ticker in enumerate(universo["acciones_ar"]):
        adr = _caminata(dias, 25.0 + idx * 2.0, 0.10, 0.36, azar, factor_arg, 0.65)
        ar = [(d, round(p_adr * v_ccl / 10.0, 4)) for (d, p_adr), (_, v_ccl) in zip(adr, ccl)]
        db.guardar_serie(base, f"ar:{ticker}", ar, "sintetico")
        db.guardar_serie(base, f"adr:{ticker}", adr, "sintetico")

    # Bonos coherentes con cronogramas de bonos.json
    liq = rf_flujos.liquidacion(hoy, bonos_cfg["feriados_fijos"])
    ccl_hoy = ccl[-1][1]
    tirs_objetivo = {
        "AL29": 0.145,
        "AL30": 0.142,
        "AL35": 0.132,
        "AE38": 0.135,
        "AL41": 0.128,
        "GD29": 0.136,
        "GD30": 0.133,
        "GD35": 0.124,
        "GD38": 0.127,
        "GD41": 0.121,
        "GD46": 0.122,
    }
    panel_bonos: dict[str, dict] = {}
    dias_bonos = dias[-min(len(dias), 1500) :]
    for idx, ticker in enumerate(bonos_cfg["bonos"]):
        tir_hoy = tirs_objetivo[ticker]
        precio_usd = round(rf_rendimiento.precio_desde_tir(ticker, tir_hoy, liq, bonos_cfg), 2)
        panel_bonos[ticker] = {"c": round(precio_usd * ccl_hoy, 2), "v": 1_200_000 + idx * 50_000, "var": 0.0}
        panel_bonos[f"{ticker}D"] = {"c": precio_usd, "v": 220_000 + idx * 15_000, "var": 0.0}
        serie_b = _caminata(dias_bonos, max(20.0, precio_usd * 0.75), 0.05, 0.22, azar, factor_arg, 0.45)
        serie_b[-1] = (hoy, precio_usd)
        db.guardar_serie(base, f"bono:{ticker}", serie_b, "sintetico")
    db.guardar_foto(base, "arg_bonds", panel_bonos)

    # Paneles locales y tasas
    db.guardar_foto(
        base,
        "arg_stocks",
        {
            t: {"c": round(db.leer_serie(base, f"ar:{t}")[-1][1], 2), "v": 1_500_000 + i * 100_000, "var": 0.0}
            for i, t in enumerate(universo["acciones_ar"])
        },
    )
    cedears = {}
    for i, t in enumerate(universo["renta_variable"]):
        p_ars = round(series_rv[t][-1][1] * ccl_hoy / 10.0, 2)
        cedears[t] = {"c": p_ars, "v": 25_000 + i * 1_000, "var": 0.0}
        cedears[f"{t}C"] = {"c": round(p_ars / ccl_hoy, 4), "v": 1_000, "var": 0.0}
    db.guardar_foto(base, "arg_cedears", cedears)
    db.guardar_foto(base, "ccl_implicito", {"SPY": round(ccl_hoy, 2), "QQQ": round(ccl_hoy * 1.002, 2)})

    # Letras: varias a 3m, 6m y 9m para cubrir tanto cartera mensual como planes
    letras_lista = []
    notas_panel = {}
    for ticker, dias_vto, tem_pct, vol in (
        ("S0080", 80, 2.55, 45_000_000_000.0),
        ("S0150", 150, 2.65, 62_000_000_000.0),
        ("S0240", 240, 2.75, 28_000_000_000.0),
    ):
        vence = hoy + timedelta(days=dias_vto)
        tem = tem_pct / 100.0
        tea = (1.0 + tem) ** (365.0 / 30.0) - 1.0
        tna = tem * (365.0 / 30.0)
        precio_letra = round(100.0 / ((1.0 + tem) ** (dias_vto / 30.0)), 4)
        notas_panel[ticker] = {"c": precio_letra, "v": vol / 1000.0, "var": 0.0}
        letras_lista.append(
            {
                "ticker": ticker,
                "fechaVencimiento": vence.isoformat(),
                "temPorcentaje": round(tem_pct, 4),
                "teaPorcentaje": round(tea * 100.0, 4),
                "tnaPorcentaje": round(tna * 100.0, 4),
                "volumenEfectivoArs": vol,
            }
        )
    db.guardar_foto(base, "arg_notes", notas_panel)
    db.guardar_foto(base, "letras", {"fechaActualizacion": hoy.isoformat(), "letras": letras_lista})
    db.guardar_foto(base, "caucion", [[1, 24.0], [7, 25.5], [14, 26.2], [30, 27.0]])
    db.guardar_foto(
        base,
        "plazo_fijo",
        [{"entidad": "Banco Nación", "tna": 0.30}, {"entidad": "Banco Provincia", "tna": 0.29}],
    )

    # Fondos de las 4 categorías
    fci_lista = []
    for idx, cat in enumerate(("mercadoDinero", "rentaFija", "rentaVariable", "rentaMixta")):
        vcp = round(1200.0 + idx * 350.0, 2)
        fci_lista.append(
            {
                "fondo": f"Fondo Sintético {cat}",
                "categoria": cat,
                "vcp": vcp,
                "patrimonio": (4 - idx) * 10_000_000_000.0,
                "fecha": hoy.isoformat(),
                "antes": {
                    "1m": [round(vcp / 1.025, 2), (hoy - timedelta(days=30)).isoformat()],
                    "3m": [round(vcp / 1.08, 2), (hoy - timedelta(days=91)).isoformat()],
                    "12m": [round(vcp / 1.35, 2), (hoy - timedelta(days=365)).isoformat()],
                },
            }
        )
    db.guardar_foto(base, "fci", fci_lista)
    db.guardar_foto(base, "fuentes", [{"fuente": "sintetico", "ok": True, "detalle": ""}])
    base.commit()
    return base
