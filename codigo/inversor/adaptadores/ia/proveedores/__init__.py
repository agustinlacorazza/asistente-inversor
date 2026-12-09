"""Adaptadores oficiales de proveedores IA (`15` §2) y utilidades de pasarela."""

from inversor.adaptadores.ia.proveedores.claude import AdaptadorClaude
from inversor.adaptadores.ia.proveedores.comun import (
    sanear_mensaje_error,
    sin_seguimiento,
    validar_url_https_remota,
    validar_url_local,
)
from inversor.adaptadores.ia.proveedores.fabrica import (
    construir_pasarela,
    crear_adaptador_proveedor,
    crear_proveedores_disponibles,
    sdk_instalado,
)
from inversor.adaptadores.ia.proveedores.gemini import AdaptadorGemini
from inversor.adaptadores.ia.proveedores.local import AdaptadorLocal
from inversor.adaptadores.ia.proveedores.openai import AdaptadorOpenAI
from inversor.adaptadores.ia.proveedores.openrouter import AdaptadorOpenRouter
from inversor.adaptadores.ia.proveedores.simulado import ErrorProveedorSimulado, ProveedorSimulado

__all__ = [
    "AdaptadorClaude",
    "AdaptadorGemini",
    "AdaptadorLocal",
    "AdaptadorOpenAI",
    "AdaptadorOpenRouter",
    "ErrorProveedorSimulado",
    "ProveedorSimulado",
    "construir_pasarela",
    "crear_adaptador_proveedor",
    "crear_proveedores_disponibles",
    "sanear_mensaje_error",
    "sdk_instalado",
    "sin_seguimiento",
    "validar_url_https_remota",
    "validar_url_local",
]
