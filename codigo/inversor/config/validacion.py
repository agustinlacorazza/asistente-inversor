"""Validación de perfil, universo, bonos y configuración de planes."""

from __future__ import annotations

import math
from typing import Any, TypeGuard

from pydantic import ValidationError

from inversor.nucleo.formato import num

from .carga import CLASES_PERFIL, COSTOS_PLAN, LIMITES_PLAN, PERFILES_PLAN, config
from .modelos import (
    CatalogoComisiones,
    ConfigPlanes,
    CronogramaBonos,
    Perfil,
    Universo,
    formatear_errores_pydantic,
)

SIN_VEHICULOS = ("bonos_usd", "pesos")
APORTE_MAXIMO = 10_000_000_000
RANGOS_LIMITES: dict[str, tuple[int, int]] = {
    "max_deuda_tesoro_ar": (0, 60),
    "max_por_instrumento": (1, 50),
    "max_por_tema": (0, 40),
    "min_liquidez": (0, 50),
    "banda_clase_pp": (0, 15),
    "banda_instrumento_pp": (0, 10),
    "umbral_rebalanceo_pp": (0, 20),
}


def _numero(x: Any) -> TypeGuard[int | float]:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _agregar_sin_duplicar(errores: list[str], nuevos: list[str]) -> None:
    existentes = set(errores)
    for msg in nuevos:
        if msg not in existentes:
            errores.append(msg)
            existentes.add(msg)


def validar_perfil(
    datos: Any,
    universo: dict[str, Any] | None = None,
    archivo: str | None = None,
) -> list[str]:
    """Lista de errores en español; vacía si el perfil se puede usar."""
    if not isinstance(datos, dict):
        return ["El perfil tiene que ser un objeto."]
    universo = universo or config("universo")
    errores: list[str] = []

    aporte = datos.get("aporte_mensual_ars")
    if not _numero(aporte) or not 0 < aporte < APORTE_MAXIMO:
        errores.append("El aporte mensual tiene que ser un número mayor que cero.")

    asignacion = datos.get("asignacion")
    vehiculos = datos.get("vehiculos")
    limites = datos.get("limites")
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
            if clave == "umbral_rebalanceo_pp" and valor is None:
                continue
            if not _numero(valor) or not minimo <= valor <= maximo:
                errores.append(f"El límite {clave} tiene que estar entre {minimo} y {maximo}.")

    try:
        Perfil.model_validate(datos)
    except ValidationError as exc:
        _agregar_sin_duplicar(errores, formatear_errores_pydantic(exc, archivo=archivo))

    if archivo and errores:
        errores = [
            e if e.startswith(f"{archivo} ") or e.startswith(f"{archivo}:") else f"{archivo} → {e}" for e in errores
        ]
    return errores


def _validar_asignacion(asignacion: dict[str, Any]) -> list[str]:
    errores = [
        f"La clase '{c}' no existe."
        for c in asignacion
        if not (isinstance(c, str) and c.startswith("_")) and c not in CLASES_PERFIL
    ]
    for clase, nombre in CLASES_PERFIL.items():
        peso = asignacion.get(clase)
        if not _numero(peso) or not 0 <= peso <= 100:
            errores.append(f"{nombre}: el porcentaje tiene que estar entre 0 y 100.")
    if not errores:
        suma = sum(float(v) for k, v in asignacion.items() if not (isinstance(k, str) and k.startswith("_")))
        if abs(suma - 100) > 0.01:
            errores.append(f"El reparto suma {num(suma, 1)}% y tiene que sumar 100%.")
    return errores


def _validar_vehiculos(
    vehiculos: dict[str, Any],
    asignacion: dict[str, Any],
    universo: dict[str, Any],
) -> list[str]:
    errores: list[str] = []
    usados: set[str] = set()
    totales: dict[str, float | None] = {}
    renta_variable = universo.get("renta_variable", {})
    for clase, instrumentos in vehiculos.items():
        if isinstance(clase, str) and clase.startswith("_"):
            continue
        if clase not in CLASES_PERFIL or clase in SIN_VEHICULOS:
            errores.append(f"La clase '{clase}' no lleva instrumentos fijos.")
        elif not isinstance(instrumentos, dict) or not all(
            _numero(p) and p >= 0 for k, p in instrumentos.items() if not (isinstance(k, str) and k.startswith("_"))
        ):
            errores.append(f"{CLASES_PERFIL[clase]}: los instrumentos van como ticker y porcentaje.")
            totales[clase] = None
        else:
            limpios = {k: float(v) for k, v in instrumentos.items() if not (isinstance(k, str) and k.startswith("_"))}
            totales[clase] = sum(limpios.values())
            for ticker in limpios:
                if ticker not in renta_variable:
                    errores.append(f"{ticker} no está en el universo de instrumentos.")
                if ticker in usados:
                    errores.append(f"{ticker} está en más de una clase.")
                usados.add(ticker)
    for clase, nombre in CLASES_PERFIL.items():
        pedido = asignacion.get(clase)
        total = totales.get(clase, 0.0)
        if clase not in SIN_VEHICULOS and _numero(pedido) and total is not None and abs(total - float(pedido)) > 0.01:
            errores.append(f"{nombre}: los instrumentos suman {num(total, 1)}% y la clase pide {num(pedido, 1)}%.")
    return errores


def _entre(valor: Any, minimo: float, maximo: float) -> bool:
    return _numero(valor) and minimo <= float(valor) <= maximo


def validar_planes(datos: Any, archivo: str | None = None) -> list[str]:
    """Lista de errores en español; vacía si la configuración de planes se puede usar."""
    if not isinstance(datos, dict):
        return ["La configuración de planes tiene que ser un objeto JSON."]
    errores: list[str] = []
    try:
        horizontes = datos["horizontes"]
        if not horizontes or not all(
            isinstance(h, int) and not isinstance(h, bool) and 1 <= h <= 24 for h in horizontes
        ):
            errores.append("Los horizontes son meses enteros entre 1 y 24.")
        if not _entre(datos["nivel_cvar"], 0.8, 0.99):
            errores.append("nivel_cvar va entre 0,80 y 0,99.")
        if not _entre(datos["peso_estres_pct"], 0, 20):
            errores.append("peso_estres_pct va entre 0 y 20.")
        if not isinstance(datos["permitir_dolares"], bool):
            errores.append("permitir_dolares es true o false.")
        if not isinstance(datos.get("optimizar_dolares", False), bool):
            errores.append("optimizar_dolares es true o false.")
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
            and not isinstance(grueso, bool)
            and isinstance(fino, int)
            and not isinstance(fino, bool)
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

    try:
        ConfigPlanes.model_validate(datos)
    except ValidationError as exc:
        _agregar_sin_duplicar(errores, formatear_errores_pydantic(exc, archivo=archivo))

    if archivo and errores:
        errores = [
            e if e.startswith(f"{archivo} ") or e.startswith(f"{archivo}:") else f"{archivo} → {e}" for e in errores
        ]
    return errores


def validar_todo() -> list[str]:
    """Valida todos los archivos de configuración base del repositorio y su coherencia cruzada."""
    errores: list[str] = []
    universo_raw = config("universo")
    bonos_raw = config("bonos")
    perfil_raw = config("perfil")
    planes_raw = config("planes")

    universo_modelo: Universo | None = None
    try:
        universo_modelo = Universo.model_validate(universo_raw)
    except ValidationError as exc:
        errores.extend(formatear_errores_pydantic(exc, archivo="universo.json"))

    try:
        CronogramaBonos.model_validate(bonos_raw)
    except ValidationError as exc:
        errores.extend(formatear_errores_pydantic(exc, archivo="bonos.json"))

    try:
        CatalogoComisiones.model_validate(config("comisiones"))
    except ValidationError as exc:
        errores.extend(formatear_errores_pydantic(exc, archivo="comisiones.json"))

    errores.extend(validar_perfil(perfil_raw, universo=universo_raw, archivo="perfil.json"))
    errores.extend(validar_planes(planes_raw, archivo="planes.json"))

    if universo_modelo is not None:
        conocidos = set(universo_modelo.renta_variable) | set(universo_modelo.indicadores)
        for orig, sust in planes_raw.get("sustitutos", {}).items():
            if orig not in conocidos:
                errores.append(f"planes.json → sustitutos.{orig}: ticker origen no está en el universo.")
            if sust not in conocidos:
                errores.append(f"planes.json → sustitutos.{orig}: sustituto '{sust}' no está en el universo.")
    return errores
