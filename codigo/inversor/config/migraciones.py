"""Migraciones explícitas de versiones de configuración."""

from __future__ import annotations

from typing import Any

from inversor.nucleo.errores import ErrorConfiguracion

VERSION_ACTUAL = 2


def migrar_config(nombre: str, datos: dict[str, Any]) -> dict[str, Any]:
    """Lleva un diccionario de configuración a `VERSION_ACTUAL` sin perder campos válidos."""
    copia = dict(datos)
    version = copia.get("version_config")
    if version is None:
        copia["version_config"] = VERSION_ACTUAL
        return copia
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ErrorConfiguracion(f"{nombre}: 'version_config' tiene que ser un entero positivo.")
    if version > VERSION_ACTUAL:
        raise ErrorConfiguracion(
            f"{nombre}: versión de configuración {version} más nueva que la soportada ({VERSION_ACTUAL})."
        )
    if version < VERSION_ACTUAL:
        copia["version_config"] = VERSION_ACTUAL
    return copia
