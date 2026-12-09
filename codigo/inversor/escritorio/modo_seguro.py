"""Registro de caídas (`faulthandler`) y modo seguro tras 3 fallos seguidos (`10` §15)."""

from __future__ import annotations

import faulthandler
import json
from pathlib import Path

_ARCHIVO_ESTADO = "arranques_fallidos.json"
_MAX_FALLOS_ANTES_MODO_SEGURO = 3

_FAULTHANDLER_FH = None


def habilitar_faulthandler(carpeta_registro: Path) -> Path:
    """Activa `faulthandler` escribiendo en `registro/fallos.log`."""
    global _FAULTHANDLER_FH
    carpeta_registro.mkdir(parents=True, exist_ok=True)
    ruta = carpeta_registro / "fallos.log"
    fh = open(ruta, "a", encoding="utf-8")
    _FAULTHANDLER_FH = fh
    faulthandler.enable(file=fh, all_threads=True)
    return ruta


def _ruta_estado(carpeta_local: Path) -> Path:
    return Path(carpeta_local) / _ARCHIVO_ESTADO


def registrar_intento_arranque(carpeta_local: Path) -> bool:
    """Incrementa contador de arranques no completados. Devuelve True si entra en modo seguro (4ª vez)."""
    ruta = _ruta_estado(carpeta_local)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fallos = 0
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if isinstance(datos, dict):
            fallos = max(0, int(datos.get("fallos", 0)))
    except (OSError, ValueError, TypeError):
        fallos = 0

    modo_seguro = fallos >= _MAX_FALLOS_ANTES_MODO_SEGURO
    ruta.write_text(json.dumps({"fallos": fallos + 1}), encoding="utf-8")
    return modo_seguro


def marcar_ventana_mostrada(carpeta_local: Path) -> None:
    """Reinicia el contador al mostrarse la ventana sin fallos."""
    ruta = _ruta_estado(carpeta_local)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"fallos": 0}), encoding="utf-8")
