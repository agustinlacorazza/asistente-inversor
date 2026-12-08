"""Base en memoria (o en archivo) con datos inventados, para probar sin red."""

import math
from datetime import timedelta

from inversor.adaptadores.base import conexion, repositorios
from inversor.config.carga import config
from inversor.nucleo.fechas import hoy as hoy_actual


def serie(inicio, deriva, onda=0.04, dias=2200, fase=0.0):
    hoy = hoy_actual()
    puntos = []
    for i in range(dias, -1, -1):
        d = hoy - timedelta(days=i)
        if d.weekday() < 5:
            t = dias - i
            puntos.append((d, inicio * (1 + deriva) ** (t / 365) * (1 + onda * math.sin(t / 37 + fase))))
    return puntos


def crear(ruta=":memory:"):
    base = conexion.abrir(ruta)
    universo = config("universo")
    hoy = hoy_actual()
    for i, ticker in enumerate(universo["renta_variable"]):
        repositorios.guardar_serie(base, f"px:{ticker}", serie(100, 0.04 + i * 0.002, fase=i), "prueba")
    for simbolo, nivel in {
        "CL=F": 80,
        "BZ=F": 85,
        "^IRX": 4,
        "^FVX": 4.5,
        "^TNX": 5,
        "DX-Y.NYB": 100,
        "^VIX": 20,
        "ARGT": 60,
        "EMB": 90,
        "EFA": 70,
        "BTC-USD": 40000,
    }.items():
        repositorios.guardar_serie(base, f"px:{simbolo}", serie(nivel, 0.0, 0.02), "prueba")
    for casa, nivel in (("ccl", 1200), ("mep", 1150), ("oficial", 1100)):
        repositorios.guardar_serie(base, f"dolar:{casa}", serie(nivel, 0.2, 0.01), "prueba")
    repositorios.guardar_serie(base, "riesgo_pais", serie(800, 0.0), "prueba")
    for clave, nivel in {
        "reservas": 40000,
        "badlar": 25,
        "tamar": 26,
        "inflacion_mensual": 2.2,
        "inflacion_anual": 33,
        "rem_12m": 23,
        "banda_superior": 1900,
        "banda_inferior": 900,
    }.items():
        repositorios.guardar_serie(base, f"bcra:{clave}", serie(nivel, 0.0, 0.005), "prueba")
    for ticker in universo["acciones_ar"]:
        repositorios.guardar_serie(base, f"ar:{ticker}", serie(3000, 0.25), "prueba")
        repositorios.guardar_serie(base, f"adr:{ticker}", serie(40, 0.1), "prueba")

    bonos = {}
    for ticker, precio in {
        "AL29": 52,
        "AL30": 51,
        "AL35": 64,
        "GD29": 53,
        "GD30": 53,
        "GD35": 68,
        "GD38": 72,
        "AE38": 67,
        "AL41": 60,
        "GD41": 64,
        "GD46": 61,
    }.items():
        bonos[ticker] = {"c": precio * 1650, "v": 1e6, "var": 0}
        bonos[f"{ticker}D"] = {"c": precio, "v": 1e5, "var": 0}
    repositorios.guardar_foto(base, "arg_bonds", bonos)
    for ticker, precio in {
        "AL29": 52,
        "AL30": 51,
        "AL35": 64,
        "GD29": 53,
        "GD30": 53,
        "GD35": 68,
        "GD38": 72,
        "AE38": 67,
        "AL41": 60,
        "GD41": 64,
        "GD46": 61,
    }.items():
        repositorios.guardar_serie(base, f"bono:{ticker}", serie(precio, 0.05, 0.03, dias=1800), "prueba")
    repositorios.guardar_foto(
        base,
        "arg_stocks",
        {t: {"c": 3000, "v": 1000 * (i + 1), "var": 0} for i, t in enumerate(universo["acciones_ar"])},
    )
    repositorios.guardar_foto(base, "caucion", [[1, 22.0], [7, 23.0], [30, 25.0]])
    repositorios.guardar_foto(
        base, "arg_cedears", {t: {"c": 15000, "v": 5000, "var": 0} for t in universo["renta_variable"]}
    )
    repositorios.guardar_foto(base, "arg_notes", {"S0001": {"c": 105, "v": 1e9, "var": 0}})
    vence = hoy + timedelta(days=120)
    repositorios.guardar_foto(
        base,
        "letras",
        {
            "fechaActualizacion": hoy.isoformat(),
            "letras": [
                {
                    "ticker": "S0001",
                    "fechaVencimiento": vence.isoformat(),
                    "temPorcentaje": 2.4,
                    "teaPorcentaje": 32.9,
                    "tnaPorcentaje": 29.2,
                    "volumenEfectivoArs": 5e10,
                }
            ],
        },
    )
    repositorios.guardar_foto(base, "fuentes", [{"fuente": "prueba", "ok": True, "detalle": ""}])
    base.commit()
    return base
