"""Dominio puro de estimación y línea de tiempo para análisis con IA."""

from .estimador import (
    EstimacionTiempoIA,
    EtapaLineaTiempo,
    MuestraVelocidadIA,
    PasoPlanIA,
    PlanEjecucionIA,
    ProgresoVivoIA,
    es_modelo_razonador,
    estimar_duracion_plan,
    estimar_tokens_paso,
    formatear_rango_humano,
    normalizar_perfil_hardware,
    plazo_adaptativo_local,
    recalcular_eta_vivo,
)

__all__ = [
    "EtapaLineaTiempo",
    "EstimacionTiempoIA",
    "MuestraVelocidadIA",
    "PasoPlanIA",
    "PlanEjecucionIA",
    "ProgresoVivoIA",
    "es_modelo_razonador",
    "estimar_duracion_plan",
    "estimar_tokens_paso",
    "formatear_rango_humano",
    "normalizar_perfil_hardware",
    "plazo_adaptativo_local",
    "recalcular_eta_vivo",
]
