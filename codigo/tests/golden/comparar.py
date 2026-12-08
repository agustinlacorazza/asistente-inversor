"""Comparador recursivo de instantáneas JSON con tolerancia numérica y reporte legible."""

from __future__ import annotations

import math
from pathlib import Path


def comparar(
    esperado: object,
    actual: object,
    rel: float = 1e-9,
    abs_tol: float = 1e-12,
    ruta: str = "raiz",
) -> list[dict]:
    """Devuelve lista de diferencias {ruta, viejo, nuevo, diferencia}."""
    if isinstance(esperado, bool) or isinstance(actual, bool):
        if esperado is not actual:
            return [{"ruta": ruta, "viejo": esperado, "nuevo": actual, "diferencia": "booleano distinto"}]
        return []
    if isinstance(esperado, (int, float)) and isinstance(actual, (int, float)):
        if isinstance(esperado, int) and isinstance(actual, int):
            if esperado != actual:
                return [{"ruta": ruta, "viejo": esperado, "nuevo": actual, "diferencia": actual - esperado}]
            return []
        if math.isnan(esperado) and math.isnan(actual):
            return []
        if not math.isclose(float(esperado), float(actual), rel_tol=rel, abs_tol=abs_tol):
            return [
                {
                    "ruta": ruta,
                    "viejo": esperado,
                    "nuevo": actual,
                    "diferencia": float(actual) - float(esperado),
                }
            ]
        return []
    if type(esperado) is not type(actual):
        return [
            {
                "ruta": ruta,
                "viejo": repr(esperado)[:120],
                "nuevo": repr(actual)[:120],
                "diferencia": f"tipo {type(esperado).__name__} != {type(actual).__name__}",
            }
        ]
    if isinstance(esperado, dict):
        diffs: list[dict] = []
        claves_e = set(esperado)
        claves_a = set(actual)
        for faltante in sorted(claves_e - claves_a):
            diffs.append(
                {
                    "ruta": f"{ruta}.{faltante}",
                    "viejo": esperado[faltante],
                    "nuevo": "<falta>",
                    "diferencia": "clave faltante",
                }
            )
        for sobrante in sorted(claves_a - claves_e):
            diffs.append(
                {
                    "ruta": f"{ruta}.{sobrante}",
                    "viejo": "<ausente>",
                    "nuevo": actual[sobrante],
                    "diferencia": "clave nueva",
                }
            )
        for clave in sorted(claves_e & claves_a):
            diffs.extend(comparar(esperado[clave], actual[clave], rel=rel, abs_tol=abs_tol, ruta=f"{ruta}.{clave}"))
        return diffs
    if isinstance(esperado, list):
        diffs = []
        if len(esperado) != len(actual):
            diffs.append(
                {
                    "ruta": f"{ruta}.len",
                    "viejo": len(esperado),
                    "nuevo": len(actual),
                    "diferencia": f"largo {len(esperado)} != {len(actual)}",
                }
            )
        for idx, (e_item, a_item) in enumerate(zip(esperado, actual)):
            diffs.extend(comparar(e_item, a_item, rel=rel, abs_tol=abs_tol, ruta=f"{ruta}[{idx}]"))
        return diffs
    if esperado != actual:
        return [{"ruta": ruta, "viejo": esperado, "nuevo": actual, "diferencia": "valor distinto"}]
    return []


def formatear_diferencias(diffs: list[dict], limite: int = 30) -> str:
    lineas = [f"Se encontraron {len(diffs)} diferencias:"]
    for d in diffs[:limite]:
        lineas.append(f"  - {d['ruta']}: viejo={d['viejo']!r} | nuevo={d['nuevo']!r} | dif={d['diferencia']!r}")
    if len(diffs) > limite:
        lineas.append(f"  ... y {len(diffs) - limite} diferencias más.")
    return "\n".join(lineas)


def escribir_diferencias(ruta_md: Path, diffs_por_grupo: dict[str, list[dict]]) -> None:
    lineas = ["# Diferencias de golden master", ""]
    if not diffs_por_grupo:
        lineas.append("Sin diferencias respecto de las instantáneas previas (o generación inicial).")
    else:
        for grupo, diffs in diffs_por_grupo.items():
            lineas += [f"## {grupo}", "", "| Ruta | Viejo | Nuevo | Diferencia |", "|---|---|---|---|"]
            for d in diffs[:50]:
                lineas.append(f"| `{d['ruta']}` | `{d['viejo']}` | `{d['nuevo']}` | `{d['diferencia']}` |")
            if len(diffs) > 50:
                lineas.append(f"| … | (+{len(diffs) - 50} más) | | |")
            lineas.append("")
    ruta_md.write_text("\n".join(lineas), encoding="utf-8")
