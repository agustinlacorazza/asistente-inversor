"""Rutas base del proyecto y de datos de la persona."""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
CONFIG = RAIZ / "codigo" / "config"
SOFTWARE = RAIZ / "software"
WEB = SOFTWARE / "web"
DATOS = Path(os.environ.get("INVERSOR_DATOS") or SOFTWARE / "datos")
INFORMES = Path(os.environ.get("INVERSOR_INFORMES") or SOFTWARE / "informes")
