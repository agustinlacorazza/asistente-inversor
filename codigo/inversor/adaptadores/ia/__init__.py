"""Adaptadores por proveedor de IA."""

from inversor.adaptadores.ia.legado import PasarelaLegada
from inversor.adaptadores.ia.proveedores import (
    CLASES,
    URL_PRUEBA,
    Claude,
    ErrorIA,
    Gemini,
    OpenAI,
    ajustes,
    clave_activa,
    crear,
    enviar_https,
    estado,
    probar,
    sin_seguimiento,
)

__all__ = [
    "CLASES",
    "URL_PRUEBA",
    "Claude",
    "ErrorIA",
    "Gemini",
    "OpenAI",
    "PasarelaLegada",
    "ajustes",
    "clave_activa",
    "crear",
    "enviar_https",
    "estado",
    "probar",
    "sin_seguimiento",
]
