"""Adaptadores de proveedores IA y pasarela unificada (`15`)."""

from inversor.adaptadores.ia.legado import PasarelaLegada
from inversor.adaptadores.ia.local_gestor import (
    CATALOGO_LOCAL_TOP3,
    GESTOR_LOCAL,
    URL_DESCARGA_OLLAMA,
    OllamaNoInstaladoError,
)
from inversor.adaptadores.ia.pasarela import PasarelaUnificada, agregar_telemetria_periodo, elegir_modelo_disponible
from inversor.adaptadores.ia.proveedores import (
    AdaptadorClaude,
    AdaptadorGemini,
    AdaptadorLocal,
    AdaptadorOpenAI,
    AdaptadorOpenRouter,
    ErrorProveedorSimulado,
    ProveedorSimulado,
    construir_pasarela,
    crear_adaptador_proveedor,
    crear_proveedores_disponibles,
    sdk_instalado,
    sin_seguimiento,
)
from inversor.nucleo.errores import ErrorIA

__all__ = [
    "CATALOGO_LOCAL_TOP3",
    "GESTOR_LOCAL",
    "OllamaNoInstaladoError",
    "URL_DESCARGA_OLLAMA",
    "AdaptadorClaude",
    "AdaptadorGemini",
    "AdaptadorLocal",
    "AdaptadorOpenAI",
    "AdaptadorOpenRouter",
    "ErrorIA",
    "ErrorProveedorSimulado",
    "PasarelaLegada",
    "PasarelaUnificada",
    "ProveedorSimulado",
    "agregar_telemetria_periodo",
    "construir_pasarela",
    "crear_adaptador_proveedor",
    "crear_proveedores_disponibles",
    "elegir_modelo_disponible",
    "sdk_instalado",
    "sin_seguimiento",
]
