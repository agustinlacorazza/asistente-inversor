"""Detección del modo de ejecución: desarrollo, instalado o prueba (`10` §3)."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Literal, Mapping

Modo = Literal["desarrollo", "instalado", "prueba"]


def detectar(
    *,
    congelado: bool | None = None,
    ejecutable: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> Modo:
    """Devuelve `desarrollo` desde código fuente; `instalado` o `prueba` si corre congelado."""
    es_frozen = bool(getattr(sys, "frozen", False)) if congelado is None else congelado
    if not es_frozen:
        return "desarrollo"
    entorno = os.environ if env is None else env
    if entorno.get("INVERSOR_PACK_ID") == "InversorPrueba":
        return "prueba"
    ruta_exe = str(ejecutable or sys.executable).lower()
    if "inversorprueba" in ruta_exe:
        return "prueba"
    return "instalado"
