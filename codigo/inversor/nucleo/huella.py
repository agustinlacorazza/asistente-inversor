"""Huella determinista del código fuente Python del paquete."""

import hashlib
from pathlib import Path


def huella_codigo(carpeta=None):
    """Cambia cuando cambia el código Python: reconoce un programa abierto antes de actualizar."""
    raiz = Path(carpeta) if carpeta is not None else Path(__file__).resolve().parents[1]
    resumen = hashlib.sha256()
    for ruta in sorted(raiz.rglob("*.py")):
        rel = ruta.relative_to(raiz).as_posix()
        resumen.update(rel.encode("utf-8") + b"\0" + ruta.read_bytes())
    return resumen.hexdigest()[:16]
