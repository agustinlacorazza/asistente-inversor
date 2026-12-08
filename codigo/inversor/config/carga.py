"""Lectura de configuración base (`codigo/config/*.json`) y superposición del usuario."""

import json

from inversor.nucleo import rutas
from inversor.nucleo.formato import num

CLASES_PERFIL = {
    "mercado_amplio": "Mercado amplio",
    "tecnologia_ia": "Tecnología e IA",
    "energia": "Energía",
    "refugio": "Refugio",
    "bonos_usd": "Bonos en dólares",
    "pesos": "Pesos",
}

PERFILES_PLAN = ("moderado", "alto")
LIMITES_PLAN = (
    "renta_variable",
    "argentina",
    "por_instrumento",
    "por_tema",
    "cripto",
    "acciones_ar",
    "liquidez_minima",
)
COSTOS_PLAN = ("cedear", "bonos_usd", "pesos", "acciones_ar", "liquidez")


def config(nombre):
    return json.loads((rutas.CONFIG / f"{nombre}.json").read_text(encoding="utf-8"))


def _superponer(base, encima):
    """Fusión por claves: los objetos se combinan; el resto (y los instrumentos de cada clase) se reemplaza."""
    salida = dict(base)
    for clave, valor in encima.items():
        previo = salida.get(clave)
        if clave == "vehiculos" and isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = {**previo, **valor}
        elif isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = _superponer(previo, valor)
        else:
            salida[clave] = valor
    return salida


def perfil():
    """El perfil de ejemplo (`config/perfil.json`) con lo que cargó el usuario encima."""
    ejemplo = config("perfil")
    ruta = rutas.DATOS / "perfil_usuario.json"
    if not ruta.is_file():
        return ejemplo
    try:
        propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise ValueError(f"No se pudo leer tu perfil ({ruta}): {e}") from e
    if not isinstance(propio, dict):
        raise ValueError(f"Tu perfil ({ruta}) tiene que ser un objeto JSON.")
    return _superponer(ejemplo, {"es_ejemplo": False, **propio})


def planes_config():
    """Configuración de los planes a 3 y 6 meses (`config/planes.json` + `planes_usuario.json`)."""
    from .validacion import validar_planes

    datos = config("planes")
    ruta = rutas.DATOS / "planes_usuario.json"
    if ruta.is_file():
        try:
            propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:
            raise ValueError(f"No se pudo leer la configuración de tus planes ({ruta}): {e}") from e
        if not isinstance(propio, dict):
            raise ValueError(f"La configuración de tus planes ({ruta}) tiene que ser un objeto JSON.")
        datos = _superponer(datos, propio)
        for nombre, p in (propio.get("perfiles") or {}).items():
            if isinstance(p, dict) and "referencia" in p:
                datos["perfiles"][nombre]["referencia"] = p["referencia"]
    errores = validar_planes(datos)
    if errores:
        raise ValueError("La configuración de los planes tiene errores: " + " ".join(errores))
    return datos


__all__ = [
    "CLASES_PERFIL",
    "COSTOS_PLAN",
    "LIMITES_PLAN",
    "PERFILES_PLAN",
    "_superponer",
    "config",
    "num",
    "perfil",
    "planes_config",
]
