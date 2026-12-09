"""Adaptadores de proveedores LLM (`15` §2); re-exporta legado temporalmente durante B2."""

from inversor.adaptadores.ia.proveedores._legado_v1 import (  # noqa: F401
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
    "ajustes",
    "clave_activa",
    "crear",
    "enviar_https",
    "estado",
    "probar",
    "sin_seguimiento",
]
