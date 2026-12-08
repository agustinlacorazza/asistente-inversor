"""Reexportación de Vigia para mantener compatibilidad en la capa de escritorio."""

from inversor.api.vigia import (
    GRACIA_ADIOS,
    GRACIA_INICIAL,
    SALTO,
    SILENCIO,
    SILENCIO_CON_VENTANA,
    Vigia,
)

__all__ = [
    "GRACIA_ADIOS",
    "GRACIA_INICIAL",
    "SALTO",
    "SILENCIO",
    "SILENCIO_CON_VENTANA",
    "Vigia",
]
