"""Clientes de ArgentinaDatos (riesgo país, dólar, letras, plazos fijos y FCI)."""

from datetime import timedelta

from inversor.adaptadores.fuentes.http import ErrorFuente, pedir
from inversor.nucleo.fechas import a_fecha

ARGENTINADATOS = "https://api.argentinadatos.com/v1"
CATEGORIAS_FCI = ("mercadoDinero", "rentaFija", "rentaVariable", "rentaMixta")


def riesgo_pais(viejos=None):
    filas = pedir(f"{ARGENTINADATOS}/finanzas/indices/riesgo-pais", viejos=viejos)
    return sorted((a_fecha(f["fecha"]), float(f["valor"])) for f in filas)


def dolar_historico(casa, viejos=None):
    filas = pedir(f"{ARGENTINADATOS}/cotizaciones/dolares/{casa}", viejos=viejos)
    return sorted((a_fecha(f["fecha"]), float(f["venta"])) for f in filas if f.get("venta"))


def letras(viejos=None):
    return pedir(f"{ARGENTINADATOS}/finanzas/letras", viejos=viejos)


def plazos_fijos(viejos=None):
    filas = pedir(f"{ARGENTINADATOS}/finanzas/tasas/plazoFijo", viejos=viejos)
    return [{"entidad": f["entidad"], "tna": f["tnaClientes"]} for f in filas if f.get("tnaClientes")]


def fci(fecha="ultimo", viejos=None):
    """{fondo: {categoria, vcp, patrimonio, fecha}}. La fuente publica el valor cada 1.000 cuotapartes."""
    salida = {}
    ruta = fecha if isinstance(fecha, str) else f"{fecha:%Y/%m/%d}"
    for categoria in CATEGORIAS_FCI:
        try:
            filas = pedir(f"{ARGENTINADATOS}/finanzas/fci/{categoria}/{ruta}", intentos=1, viejos=viejos)
        except ErrorFuente:
            continue
        for f in filas:
            if f.get("vcp"):
                salida[f["fondo"]] = {
                    "categoria": categoria,
                    "vcp": f["vcp"],
                    "patrimonio": f.get("patrimonio") or 0,
                    "fecha": f.get("fecha"),
                }
    return salida


def fci_cerca_de(dia, nombres, atras=16, adelante=7, viejos=None):
    """Valor de cada fondo en la fecha más cercana a `dia`. La fuente tiene días incompletos."""
    hallados, falta = {}, set(nombres)
    for salto in [*range(0, -atras - 1, -1), *range(1, adelante + 1)]:
        d = dia + timedelta(days=salto)
        if d.weekday() >= 5:
            continue
        for nombre, datos in fci(d, viejos=viejos).items():
            if nombre in falta:
                hallados[nombre] = {**datos, "fecha": d.isoformat()}
                falta.discard(nombre)
        if not falta:
            break
    return hallados
