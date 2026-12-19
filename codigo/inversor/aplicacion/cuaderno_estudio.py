"""Arma el cuaderno de datos del estudio económico leyendo la base (sin red)."""

from __future__ import annotations

from datetime import date
from typing import Any

from inversor.dominio.estudio.cuaderno import INDICADORES, Cuaderno, armar_cuaderno

_EXTRA = ("px:SPY",)


def _foto(repo: Any, nombre: str) -> Any:
    datos, _ = repo.leer_foto(nombre)
    return datos


def construir_cuaderno(repo: Any, hoy: date) -> Cuaderno:
    """Todas las series del catálogo del cuaderno más las fotos de letras y bonos CER (para breakeven y liquidez)."""
    nombres = {i.serie for i in INDICADORES} | set(_EXTRA)
    series = {n: repo.leer_serie(n) for n in nombres}
    letras = _foto(repo, "letras")
    bonos = _foto(repo, "bonos_cer")
    lista = letras.get("letras", letras) if isinstance(letras, dict) else letras
    return armar_cuaderno(
        series,
        hoy,
        letras=lista if isinstance(lista, list) else None,
        bonos_cer=bonos if isinstance(bonos, dict) else None,
    )
