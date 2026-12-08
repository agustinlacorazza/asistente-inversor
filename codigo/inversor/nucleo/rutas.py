"""Rutas base del proyecto y de datos de la persona."""

from __future__ import annotations

import os
from pathlib import Path

RAIZ: Path = Path(__file__).resolve().parents[3]
CONFIG: Path = RAIZ / "codigo" / "config"
SOFTWARE: Path = RAIZ / "software"
WEB: Path = SOFTWARE / "web"
DATOS: Path = Path(os.environ.get("INVERSOR_DATOS") or SOFTWARE / "datos")
INFORMES: Path = Path(os.environ.get("INVERSOR_INFORMES") or SOFTWARE / "informes")
