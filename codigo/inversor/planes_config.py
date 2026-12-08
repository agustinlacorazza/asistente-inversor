"""Configuración de los planes a 3 y 6 meses: `config/planes.json` con lo del usuario encima."""

import json

from . import comun
from .perfil import _numero

PERFILES = ("moderado", "alto")
LIMITES = ("renta_variable", "argentina", "por_instrumento", "por_tema", "cripto", "acciones_ar", "liquidez_minima")
COSTOS = ("cedear", "bonos_usd", "pesos", "acciones_ar", "liquidez")


def cargar():
    datos = comun.config("planes")
    ruta = comun.DATOS / "planes_usuario.json"
    if ruta.is_file():
        try:
            propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:
            raise ValueError(f"No se pudo leer la configuración de tus planes ({ruta}): {e}") from e
        if not isinstance(propio, dict):
            raise ValueError(f"La configuración de tus planes ({ruta}) tiene que ser un objeto JSON.")
        datos = comun._superponer(datos, propio)
        for nombre, p in (propio.get("perfiles") or {}).items():  # la referencia se reemplaza, no se mezcla
            if isinstance(p, dict) and "referencia" in p:
                datos["perfiles"][nombre]["referencia"] = p["referencia"]
    errores = validar(datos)
    if errores:
        raise ValueError("La configuración de los planes tiene errores: " + " ".join(errores))
    return datos


def _entre(valor, minimo, maximo):
    return _numero(valor) and minimo <= valor <= maximo


def validar(datos):
    """Lista de errores en español; vacía si se puede usar."""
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
        for clave in COSTOS:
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
        for nombre in PERFILES:
            p = datos["perfiles"][nombre]
            if set(p["referencia"]) - {"SPY", "^IRX"} or abs(sum(p["referencia"].values()) - 100) > 0.01:
                errores.append(f"La referencia de {nombre} combina SPY y ^IRX y suma 100.")
            for limite in LIMITES:
                if not _entre(p["limites"].get(limite), 0, 100):
                    errores.append(f"{nombre}: el límite {limite} va entre 0 y 100.")
    except (KeyError, TypeError, AttributeError) as e:
        errores.append(f"Falta o está mal la clave {e}.")
    return errores
