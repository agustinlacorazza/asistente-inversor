"""Lectura tipada de configuración (`codigo/config/*.json`), superposición y exportación de esquemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion
from inversor.nucleo.formato import num

from .migraciones import migrar_config
from .modelos import (
    CatalogoComisiones,
    ConfigPlanes,
    CronogramaBonos,
    Perfil,
    Universo,
    formatear_errores_pydantic,
)

CLASES_PERFIL: dict[str, str] = {
    "mercado_amplio": "Mercado amplio",
    "tecnologia_ia": "Tecnología e IA",
    "energia": "Energía",
    "refugio": "Refugio",
    "bonos_usd": "Bonos en dólares",
    "pesos": "Pesos",
}

PERFILES_PLAN: tuple[str, ...] = ("moderado", "alto")
LIMITES_PLAN: tuple[str, ...] = (
    "renta_variable",
    "argentina",
    "por_instrumento",
    "por_tema",
    "cripto",
    "acciones_ar",
    "liquidez_minima",
)
COSTOS_PLAN: tuple[str, ...] = ("cedear", "bonos_usd", "pesos", "acciones_ar", "liquidez")


def config(nombre: str) -> dict[str, Any]:
    """Lee un archivo JSON de `codigo/config/<nombre>.json`."""
    ruta = rutas.CONFIG / f"{nombre}.json"
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ErrorConfiguracion(f"No se pudo leer {ruta.name}: {e}") from e
    if not isinstance(datos, dict):
        raise ErrorConfiguracion(f"{ruta.name} tiene que ser un objeto JSON.")
    return dict(datos)


def _superponer(base: dict[str, Any], encima: dict[str, Any]) -> dict[str, Any]:
    """Fusión por claves: los objetos se combinan; el resto (y los instrumentos de cada clase) se reemplaza."""
    salida: dict[str, Any] = dict(base)
    for clave, valor in encima.items():
        previo = salida.get(clave)
        if clave == "vehiculos" and isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = {**previo, **valor}
        elif isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = _superponer(previo, valor)
        else:
            salida[clave] = valor
    return salida


def perfil() -> dict[str, Any]:
    """El perfil de ejemplo (`config/perfil.json`) con lo que cargó el usuario encima."""
    ejemplo = config("perfil")
    ruta = rutas.DATOS / "perfil_usuario.json"
    if not ruta.is_file():
        return ejemplo
    try:
        propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise ErrorConfiguracion(f"No se pudo leer tu perfil ({ruta.name}): {e}") from e
    if not isinstance(propio, dict):
        raise ErrorConfiguracion(f"Tu perfil ({ruta.name}) tiene que ser un objeto JSON.")
    return _superponer(ejemplo, {"es_ejemplo": False, **propio})


def cargar_universo() -> Universo:
    """Carga y valida estrictamente `universo.json`."""
    datos = migrar_config("universo.json", config("universo"))
    try:
        return Universo.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="universo.json"))) from exc


def cargar_bonos() -> CronogramaBonos:
    """Carga y valida estrictamente `bonos.json`."""
    datos = migrar_config("bonos.json", config("bonos"))
    try:
        return CronogramaBonos.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="bonos.json"))) from exc


def cargar_comisiones() -> CatalogoComisiones:
    """Carga y valida estrictamente `comisiones.json`."""
    datos = migrar_config("comisiones.json", config("comisiones"))
    try:
        return CatalogoComisiones.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="comisiones.json"))) from exc


def cargar_perfil_estricto() -> Perfil:
    """Carga, migra y valida estrictamente el perfil efectivo (base + `perfil_usuario.json`)."""
    from .validacion import validar_perfil

    archivo = "perfil_usuario.json" if (rutas.DATOS / "perfil_usuario.json").is_file() else "perfil.json"
    datos = migrar_config(archivo, perfil())
    errores = validar_perfil(datos, archivo=archivo)
    if errores:
        raise ErrorConfiguracion("; ".join(errores))
    try:
        return Perfil.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo=archivo))) from exc


def planes_config() -> dict[str, Any]:
    """Configuración de los planes a 3 y 6 meses (`config/planes.json` + `planes_usuario.json`)."""
    from .validacion import validar_planes

    datos = config("planes")
    ruta = rutas.DATOS / "planes_usuario.json"
    archivo = "planes.json"
    if ruta.is_file():
        archivo = "planes_usuario.json"
        try:
            propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:
            raise ErrorConfiguracion(f"No se pudo leer la configuración de tus planes ({ruta.name}): {e}") from e
        if not isinstance(propio, dict):
            raise ErrorConfiguracion(f"La configuración de tus planes ({ruta.name}) tiene que ser un objeto JSON.")
        datos = _superponer(datos, propio)
        for nombre, p in (propio.get("perfiles") or {}).items():
            if isinstance(p, dict) and "referencia" in p and nombre in datos.get("perfiles", {}):
                datos["perfiles"][nombre]["referencia"] = p["referencia"]
    datos = migrar_config(archivo, datos)
    errores = validar_planes(datos, archivo=archivo)
    if errores:
        raise ErrorConfiguracion("; ".join(errores))
    return datos


def cargar_planes_estricto() -> ConfigPlanes:
    """Carga y valida estrictamente `planes.json` + `planes_usuario.json`."""
    datos = planes_config()
    archivo = "planes_usuario.json" if (rutas.DATOS / "planes_usuario.json").is_file() else "planes.json"
    try:
        return ConfigPlanes.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo=archivo))) from exc


def exportar_esquemas(carpeta: Path | None = None) -> list[Path]:
    """Exporta los JSON Schema de cada archivo de configuración."""
    destino = carpeta or (rutas.CONFIG / "esquemas")
    destino.mkdir(parents=True, exist_ok=True)
    modelos: list[tuple[str, type[Universo | CronogramaBonos | Perfil | ConfigPlanes | CatalogoComisiones]]] = [
        ("perfil.schema.json", Perfil),
        ("universo.schema.json", Universo),
        ("bonos.schema.json", CronogramaBonos),
        ("planes.schema.json", ConfigPlanes),
        ("comisiones.schema.json", CatalogoComisiones),
    ]
    escritos: list[Path] = []
    for nombre_archivo, modelo in modelos:
        ruta = destino / nombre_archivo
        contenido = json.dumps(modelo.model_json_schema(), indent=2, ensure_ascii=False) + "\n"
        ruta.write_text(contenido, encoding="utf-8")
        escritos.append(ruta)
    return escritos


__all__ = [
    "CLASES_PERFIL",
    "COSTOS_PLAN",
    "LIMITES_PLAN",
    "PERFILES_PLAN",
    "_superponer",
    "cargar_bonos",
    "cargar_comisiones",
    "cargar_perfil_estricto",
    "cargar_planes_estricto",
    "cargar_universo",
    "config",
    "exportar_esquemas",
    "num",
    "perfil",
    "planes_config",
]
