"""Pasarela unificada multiproveedor de IA (`15_pasarela_ia.md`)."""

from inversor.adaptadores.ia.pasarela.modelos_orden import elegir_modelo_disponible, ordenar_modelos_proveedor
from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
from inversor.adaptadores.ia.pasarela.telemetria import agregar_telemetria_periodo

__all__ = [
    "PasarelaUnificada",
    "agregar_telemetria_periodo",
    "elegir_modelo_disponible",
    "ordenar_modelos_proveedor",
]
