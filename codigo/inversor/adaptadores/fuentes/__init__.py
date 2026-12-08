"""Adaptadores de fuentes externas, ingesta y calidad de datos."""

from inversor.adaptadores.fuentes.argentinadatos import (
    ARGENTINADATOS,
    CATEGORIAS_FCI,
    dolar_historico,
    fci,
    fci_cerca_de,
    letras,
    plazos_fijos,
    riesgo_pais,
)
from inversor.adaptadores.fuentes.bcra import BCRA, bcra
from inversor.adaptadores.fuentes.byma import BYMA, caucion
from inversor.adaptadores.fuentes.calidad import chequeos
from inversor.adaptadores.fuentes.data912 import DATA912, ccl_implicito, en_vivo, historia_bono, sin_picos
from inversor.adaptadores.fuentes.dolarapi import dolares_hoy
from inversor.adaptadores.fuentes.http import ErrorFuente, pedir
from inversor.adaptadores.fuentes.ingesta import actualizar
from inversor.adaptadores.fuentes.yahoo import ajustar_splits, yahoo

__all__ = [
    "ARGENTINADATOS",
    "BCRA",
    "BYMA",
    "CATEGORIAS_FCI",
    "DATA912",
    "ErrorFuente",
    "actualizar",
    "ajustar_splits",
    "bcra",
    "caucion",
    "ccl_implicito",
    "chequeos",
    "dolar_historico",
    "dolares_hoy",
    "en_vivo",
    "fci",
    "fci_cerca_de",
    "historia_bono",
    "letras",
    "pedir",
    "plazos_fijos",
    "riesgo_pais",
    "sin_picos",
    "yahoo",
]
