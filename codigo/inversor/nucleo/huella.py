"""Huellas deterministas de código y de datos JSON canónicos."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def huella_json(datos: Any) -> str:
    """Devuelve SHA-256 hex (64 chars) determinista sobre JSON canónico."""
    serializado = json.dumps(
        datos,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(serializado.encode("utf-8")).hexdigest()


def huella_codigo(carpeta: Path | str | None = None, incluir_web: bool = False) -> str:
    """Cambia cuando cambia el código Python: reconoce un programa abierto antes de actualizar."""
    raiz = Path(carpeta) if carpeta is not None else Path(__file__).resolve().parents[1]
    resumen = hashlib.sha256()
    for ruta in sorted(raiz.rglob("*.py")):
        rel = ruta.relative_to(raiz).as_posix()
        resumen.update(rel.encode("utf-8") + b"\0" + ruta.read_bytes())
    if incluir_web:
        web = raiz.parent.parent / "software" / "web"
        if web.is_dir():
            for ruta in sorted(p for p in web.rglob("*") if p.is_file()):
                rel = ruta.relative_to(web).as_posix()
                resumen.update(rel.encode("utf-8") + b"\0" + ruta.read_bytes())
    return resumen.hexdigest()[:16]
