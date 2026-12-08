"""Validación del perfil. La carga (ejemplo + lo del usuario) está en `comun.perfil()`."""

import math

from . import comun
from .cartera import CLASES

SIN_VEHICULOS = ("bonos_usd", "pesos")  # se eligen por reglas, no por ticker fijo
APORTE_MAXIMO = 10_000_000_000

# (mínimo, máximo) que se aceptan para cada límite, en puntos porcentuales
RANGOS_LIMITES = {
    "max_deuda_tesoro_ar": (0, 60),
    "max_por_instrumento": (1, 50),
    "max_por_tema": (0, 40),
    "min_liquidez": (0, 50),
    "banda_clase_pp": (0, 15),
    "banda_instrumento_pp": (0, 10),
}


def _numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def validar(datos, universo=None):
    """Lista de errores en español; vacía si el perfil se puede usar."""
    if not isinstance(datos, dict):
        return ["El perfil tiene que ser un objeto."]
    universo = universo or comun.config("universo")
    errores = []

    aporte = datos.get("aporte_mensual_ars")
    if not _numero(aporte) or not 0 < aporte < APORTE_MAXIMO:
        errores.append("El aporte mensual tiene que ser un número mayor que cero.")

    asignacion, vehiculos, limites = (datos.get(c) for c in ("asignacion", "vehiculos", "limites"))
    if not isinstance(asignacion, dict):
        errores.append("Falta el reparto por clase (asignacion).")
    else:
        errores += _validar_asignacion(asignacion)
        if not isinstance(vehiculos, dict):
            errores.append("Faltan los instrumentos por clase (vehiculos).")
        else:
            errores += _validar_vehiculos(vehiculos, asignacion, universo)

    if not isinstance(limites, dict):
        errores.append("Faltan los límites.")
    else:
        for clave, (minimo, maximo) in RANGOS_LIMITES.items():
            valor = limites.get(clave)
            if not _numero(valor) or not minimo <= valor <= maximo:
                errores.append(f"El límite {clave} tiene que estar entre {minimo} y {maximo}.")
    return errores


def _validar_asignacion(asignacion):
    errores = [f"La clase '{c}' no existe." for c in asignacion if c not in CLASES]
    for clase, nombre in CLASES.items():
        peso = asignacion.get(clase)
        if not _numero(peso) or not 0 <= peso <= 100:
            errores.append(f"{nombre}: el porcentaje tiene que estar entre 0 y 100.")
    if not errores:
        suma = sum(asignacion.values())
        if abs(suma - 100) > 0.01:
            errores.append(f"El reparto suma {comun.num(suma, 1)}% y tiene que sumar 100%.")
    return errores


def _validar_vehiculos(vehiculos, asignacion, universo):
    errores, usados, totales = [], set(), {}
    for clase, instrumentos in vehiculos.items():
        if clase not in CLASES or clase in SIN_VEHICULOS:
            errores.append(f"La clase '{clase}' no lleva instrumentos fijos.")
        elif not isinstance(instrumentos, dict) or not all(_numero(p) and p >= 0 for p in instrumentos.values()):
            errores.append(f"{CLASES[clase]}: los instrumentos van como ticker y porcentaje.")
            totales[clase] = None
        else:
            totales[clase] = sum(instrumentos.values())
            for ticker in instrumentos:
                if ticker not in universo["renta_variable"]:
                    errores.append(f"{ticker} no está en el universo de instrumentos.")
                if ticker in usados:
                    errores.append(f"{ticker} está en más de una clase.")
                usados.add(ticker)
    for clase, nombre in CLASES.items():
        pedido, total = asignacion.get(clase), totales.get(clase, 0)
        if clase not in SIN_VEHICULOS and _numero(pedido) and total is not None and abs(total - pedido) > 0.01:
            errores.append(
                f"{nombre}: los instrumentos suman {comun.num(total, 1)}% y la clase pide {comun.num(pedido, 1)}%."
            )
    return errores
