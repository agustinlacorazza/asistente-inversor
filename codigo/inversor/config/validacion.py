"""Validación de perfil y configuración de planes."""

import math

from inversor.nucleo.formato import num

from .carga import CLASES_PERFIL, COSTOS_PLAN, LIMITES_PLAN, PERFILES_PLAN, config

SIN_VEHICULOS = ("bonos_usd", "pesos")
APORTE_MAXIMO = 10_000_000_000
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


def validar_perfil(datos, universo=None):
    """Lista de errores en español; vacía si el perfil se puede usar."""
    if not isinstance(datos, dict):
        return ["El perfil tiene que ser un objeto."]
    universo = universo or config("universo")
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
    errores = [f"La clase '{c}' no existe." for c in asignacion if c not in CLASES_PERFIL]
    for clase, nombre in CLASES_PERFIL.items():
        peso = asignacion.get(clase)
        if not _numero(peso) or not 0 <= peso <= 100:
            errores.append(f"{nombre}: el porcentaje tiene que estar entre 0 y 100.")
    if not errores:
        suma = sum(asignacion.values())
        if abs(suma - 100) > 0.01:
            errores.append(f"El reparto suma {num(suma, 1)}% y tiene que sumar 100%.")
    return errores


def _validar_vehiculos(vehiculos, asignacion, universo):
    errores, usados, totales = [], set(), {}
    for clase, instrumentos in vehiculos.items():
        if clase not in CLASES_PERFIL or clase in SIN_VEHICULOS:
            errores.append(f"La clase '{clase}' no lleva instrumentos fijos.")
        elif not isinstance(instrumentos, dict) or not all(_numero(p) and p >= 0 for p in instrumentos.values()):
            errores.append(f"{CLASES_PERFIL[clase]}: los instrumentos van como ticker y porcentaje.")
            totales[clase] = None
        else:
            totales[clase] = sum(instrumentos.values())
            for ticker in instrumentos:
                if ticker not in universo["renta_variable"]:
                    errores.append(f"{ticker} no está en el universo de instrumentos.")
                if ticker in usados:
                    errores.append(f"{ticker} está en más de una clase.")
                usados.add(ticker)
    for clase, nombre in CLASES_PERFIL.items():
        pedido, total = asignacion.get(clase), totales.get(clase, 0)
        if clase not in SIN_VEHICULOS and _numero(pedido) and total is not None and abs(total - pedido) > 0.01:
            errores.append(f"{nombre}: los instrumentos suman {num(total, 1)}% y la clase pide {num(pedido, 1)}%.")
    return errores


def _entre(valor, minimo, maximo):
    return _numero(valor) and minimo <= valor <= maximo


def validar_planes(datos):
    """Lista de errores en español; vacía si la configuración de planes se puede usar."""
    errores = []
    try:
        horizontes = datos["horizontes"]
        if not horizontes or not all(isinstance(h, int) and 1 <= h <= 24 for h in horizontes):
            errores.append("Los horizontes son meses enteros entre 1 y 24.")
        if not _entre(datos["nivel_cvar"], 0.8, 0.99):
            errores.append("nivel_cvar va entre 0,80 y 0,99.")
        if not _entre(datos["peso_estres_pct"], 0, 20):
            errores.append("peso_estres_pct va entre 0 y 20.")
        if not isinstance(datos["permitir_dolares"], bool):
            errores.append("permitir_dolares es true o false.")
        prima = datos["prima_acciones"]
        if prima["valor_anual_pct"] is not None:
            if not _entre(prima["valor_anual_pct"], 0, 12):
                errores.append("La prima de las acciones va entre 0 y 12% anual.")
            if not prima.get("fuente") or not prima.get("fecha"):
                errores.append("La prima de las acciones necesita fuente y fecha.")
        for clave in COSTOS_PLAN:
            valor = datos["costos_ida_y_vuelta_pct"].get(clave)
            if valor is not None and not _entre(valor, 0, 10):
                errores.append(f"El costo de {clave} va entre 0 y 10%.")
        grilla = datos["grilla"]
        grueso, fino = grilla["paso_grueso"], grilla["paso_fino"]
        if not (
            isinstance(grueso, int)
            and isinstance(fino, int)
            and fino > 0
            and grueso % fino == 0
            and 100 % grueso == 0
            and 100 % fino == 0
        ):
            errores.append("Los pasos de la grilla tienen que dividir a 100, y el fino al grueso.")
        for h in horizontes:
            if not _entre(datos["duracion_maxima_bonos"].get(str(h)), 0.5, 20):
                errores.append(f"Falta la duración máxima de bonos para {h} meses.")
        for nombre in PERFILES_PLAN:
            p = datos["perfiles"][nombre]
            if set(p["referencia"]) - {"SPY", "^IRX"} or abs(sum(p["referencia"].values()) - 100) > 0.01:
                errores.append(f"La referencia de {nombre} combina SPY y ^IRX y suma 100.")
            for limite in LIMITES_PLAN:
                if not _entre(p["limites"].get(limite), 0, 100):
                    errores.append(f"{nombre}: el límite {limite} va entre 0 y 100.")
    except (KeyError, TypeError, AttributeError) as e:
        errores.append(f"Falta o está mal la clave {e}.")
    return errores
