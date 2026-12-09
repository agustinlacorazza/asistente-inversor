"""Verifica que el esquema OpenAPI no recibe secretos por query ni path (`16` §2.1)."""

from __future__ import annotations

import json
from pathlib import Path

PARAMETROS_PROHIBIDOS = frozenset({"clave", "pin", "token", "secreto"})


def test_openapi_no_tiene_secretos_en_query_ni_path():
    ruta = Path(__file__).resolve().parents[3] / "codigo" / "openapi.json"
    assert ruta.is_file(), "Falta codigo/openapi.json"
    esquema = json.loads(ruta.read_text(encoding="utf-8"))
    for path, metodos in (esquema.get("paths") or {}).items():
        for metodo, spec in (metodos or {}).items():
            if not isinstance(spec, dict):
                continue
            for param in spec.get("parameters") or ():
                nombre = str(param.get("name", "")).lower()
                ubicacion = str(param.get("in", "")).lower()
                if ubicacion in ("query", "path"):
                    assert nombre not in PARAMETROS_PROHIBIDOS, (
                        f"{metodo.upper()} {path} expone '{nombre}' en {ubicacion}"
                    )
