"""Valida la paleta categórica (--s1..--s8) de interfaz/src/estilos/tokens.css."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RUTA_TOKENS = RAIZ / "interfaz" / "src" / "estilos" / "tokens.css"
RUTA_GRAFICOS = RAIZ / "interfaz" / "src" / "graficos"

RANURAS = ("--s1", "--s2", "--s3", "--s4", "--s5", "--s6", "--s7", "--s8")

# Machado, Oliveira, Fernandes (2009) severidad 1.0 en sRGB linealizado
MATRICES_MACHADO = {
    "protan": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deutan": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
}

# Viénot / Brettel (1997) sRGB lineal para tritanopía
MATRIZ_TRITAN_VIENOT = (
    (1.255528, -0.076749, -0.178779),
    (-0.078411, 0.930809, 0.147602),
    (0.004733, 0.691367, 0.303900),
)


def _srgb_a_lineal(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _hex_a_rgb_lineal(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (_srgb_a_lineal(r), _srgb_a_lineal(g), _srgb_a_lineal(b))


def _aplicar_matriz(
    rgb: tuple[float, float, float],
    matriz: tuple[tuple[float, float, float], ...],
) -> tuple[float, float, float]:
    r, g, b = rgb
    return (
        max(0.0, min(1.0, matriz[0][0] * r + matriz[0][1] * g + matriz[0][2] * b)),
        max(0.0, min(1.0, matriz[1][0] * r + matriz[1][1] * g + matriz[1][2] * b)),
        max(0.0, min(1.0, matriz[2][0] * r + matriz[2][1] * g + matriz[2][2] * b)),
    )


def _rgb_lineal_a_oklab(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = rgb
    l_cone = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m_cone = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s_cone = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (
        0.2104542553 * l_cone + 0.7936177850 * m_cone - 0.0040720468 * s_cone,
        1.9779984951 * l_cone - 2.4285922050 * m_cone + 0.4505937099 * s_cone,
        0.0259040371 * l_cone + 0.7827717662 * m_cone - 0.8086757660 * s_cone,
    )


def _delta_e(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    return math.dist(_rgb_lineal_a_oklab(c1), _rgb_lineal_a_oklab(c2)) * 100.0


def _luminancia(rgb: tuple[float, float, float]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _contraste(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    l1, l2 = sorted((_luminancia(c1), _luminancia(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _leer_bloque_tema(css: str, selector: str) -> dict[str, str]:
    patron = re.compile(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", re.S)
    m = patron.search(css)
    if not m:
        raise ValueError(f"No se encontró el selector {selector} en {RUTA_TOKENS}")
    bloque = m.group(1)
    vars_hex: dict[str, str] = {}
    for k, v in re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})\s*;", bloque):
        vars_hex[k] = v.lower()
    return vars_hex


def _graficos_tienen_tabla() -> bool:
    if not RUTA_GRAFICOS.exists():
        return False
    archivos = list(RUTA_GRAFICOS.glob("*.tsx"))
    return any("Ver como tabla" in a.read_text(encoding="utf-8") for a in archivos)


def validar() -> int:
    css = RUTA_TOKENS.read_text(encoding="utf-8")
    temas = {
        "claro": _leer_bloque_tema(css, ":root"),
        "oscuro": _leer_bloque_tema(css, '[data-tema="oscuro"]'),
    }
    con_tabla = _graficos_tienen_tabla()
    errores: list[str] = []

    for nombre, tokens in temas.items():
        superficie = _hex_a_rgb_lineal(tokens["--superficie"])
        colores = [_hex_a_rgb_lineal(tokens[r]) for r in RANURAS]

        adj_sin = [_delta_e(colores[i], colores[i + 1]) for i in range(len(colores) - 1)]
        todos_sin = [_delta_e(colores[i], colores[j]) for i in range(len(colores)) for j in range(i + 1, len(colores))]

        simulados = {
            **{cvd: [_aplicar_matriz(c, mat) for c in colores] for cvd, mat in MATRICES_MACHADO.items()},
            "tritan": [_aplicar_matriz(c, MATRIZ_TRITAN_VIENOT) for c in colores],
        }
        min_adj_cvd: dict[str, float] = {}
        min_todos_cvd: dict[str, float] = {}
        for cvd, cols_cvd in simulados.items():
            adj = [_delta_e(cols_cvd[i], cols_cvd[i + 1]) for i in range(len(cols_cvd) - 1)]
            todos = [
                _delta_e(cols_cvd[i], cols_cvd[j]) for i in range(len(cols_cvd)) for j in range(i + 1, len(cols_cvd))
            ]
            min_adj_cvd[cvd] = min(adj)
            min_todos_cvd[cvd] = min(todos)

        peor_rg_adj = min(min_adj_cvd["protan"], min_adj_cvd["deutan"])
        peor_cvd_adj = min(min_adj_cvd.values())
        contrastes = {r: _contraste(_hex_a_rgb_lineal(tokens[r]), superficie) for r in RANURAS}
        bajos = {r: cr for r, cr in contrastes.items() if cr < 3.0}

        print(
            f"[{nombre}] adj_sin={min(adj_sin):.2f} todos_sin={min(todos_sin):.2f} "
            f"peor_adj_protan_deutan={peor_rg_adj:.2f} "
            f"(protan={min_adj_cvd['protan']:.2f}, deutan={min_adj_cvd['deutan']:.2f}, "
            f"tritan={min_adj_cvd['tritan']:.2f}, peor_cvd={peor_cvd_adj:.2f}) "
            f"todos_cvd_min={min(min_todos_cvd.values()):.2f}"
        )
        if bajos:
            detalle = ", ".join(f"{r}={cr:.2f}:1" for r, cr in bajos.items())
            print(f"[{nombre}] contrastes < 3:1 ({detalle}); Ver como tabla={con_tabla}")

        if min(adj_sin) < 15.0:
            errores.append(f"{nombre}: par adyacente sin daltonismo < 15 ({min(adj_sin):.2f})")
        if peor_rg_adj < 8.0:
            errores.append(f"{nombre}: par adyacente protan/deutan < 8 ({peor_rg_adj:.2f})")
        if bajos and not con_tabla:
            errores.append(f"{nombre}: tonos < 3:1 sin 'Ver como tabla' disponible")

    if errores:
        for e in errores:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print("Paleta validada correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(validar())
