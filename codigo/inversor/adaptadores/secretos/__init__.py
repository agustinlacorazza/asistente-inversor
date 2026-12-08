"""Adaptador de almacenamiento cifrado de secretos."""

from inversor.adaptadores.secretos.boveda import (
    BOVEDA_IA,
    CANTIDAD_PREGUNTAS,
    MIN_CONTRASENA,
    Boveda,
    BovedaBloqueada,
    ClaveIncorrecta,
    ErrorSecretos,
    desproteger_dpapi,
    disponible,
    normalizar_respuesta,
    proteger_dpapi,
)

__all__ = [
    "BOVEDA_IA",
    "CANTIDAD_PREGUNTAS",
    "MIN_CONTRASENA",
    "Boveda",
    "BovedaBloqueada",
    "ClaveIncorrecta",
    "ErrorSecretos",
    "desproteger_dpapi",
    "disponible",
    "normalizar_respuesta",
    "proteger_dpapi",
]
