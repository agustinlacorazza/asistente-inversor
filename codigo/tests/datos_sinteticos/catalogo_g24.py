"""EJEMPLO INVENTADO: catálogo de comisiones sintético de G24 (casos del Economista, `g24_casos_economista.md` §2.1).

`BRK_A`, `BRK_B`, `BRK_C`, `BRK_S` y todos los porcentajes son datos de prueba: no son de mercado ni de la persona.
"""

from __future__ import annotations

from typing import Any


def _com(pct, minimo=None, *, der, iva):
    return {"comision_pct": pct, "minimo_ars": minimo, "incluye_derechos": der, "incluye_iva": iva}


def _broker(cedear, letras, bonos):
    return {"estandar": {"cedear": cedear, "letras": letras, "bonos": bonos}}


def catalogo() -> dict[str, Any]:
    sin = _com(None, None, der=None, iva=None)
    return {
        "fuentes": {},
        "mercado": {
            "derechos": {
                "cedear": {"pct": "0.05"},
                "letras": {"pct": "0.001"},
                "bonos": {"pct": "0.01"},
            },
            "iva_pct": {"valor": "21"},
            "iva_sobre_derechos": {"valor": True},
        },
        "brokers": {
            "BRK_A": {
                "nombre": "BRK_A",
                "planes": _broker(
                    _com("0.50", der=False, iva=False),
                    _com("0.20", der=False, iva=False),
                    _com("0.50", der=False, iva=False),
                ),
            },
            "BRK_B": {
                "nombre": "BRK_B",
                "planes": _broker(
                    _com("0.40", "1500", der=True, iva=False),
                    _com("0.15", der=True, iva=False),
                    _com("0.40", "1500", der=True, iva=False),
                ),
            },
            "BRK_C": {
                "nombre": "BRK_C",
                "planes": _broker(
                    _com("0.55", der=None, iva=None), _com("0.20", der=None, iva=None), _com("0.55", der=None, iva=None)
                ),
            },
            "BRK_S": {"nombre": "BRK_S", "planes": _broker(sin, sin, sin)},
        },
    }
