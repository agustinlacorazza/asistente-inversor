"""Generador determinista de las 14 escalas de 12 pasos en OKLCH (claro y oscuro) para los tokens del diseño.

Uso:
    uv run python scripts/generar_escalas.py --css          # reescribe las primitivas en tokens.css
    uv run python scripts/generar_escalas.py --verificar    # falla (exit 1) si tokens.css no coincide
    uv run python scripts/generar_escalas.py --md           # imprime las tablas de la especificación (1.3)

Solo usa `math` y `argparse`. Sin azar: mismas entradas, mismo resultado. El hex es el valor oficial; el contraste
se mide siempre sobre el hex. Las primitivas se escriben en `interfaz/src/estilos/tokens.css` entre las marcas
`@generado:inicio NOMBRE` y `@generado:fin NOMBRE`; nadie las edita a mano.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RUTA_TOKENS = RAIZ / "interfaz" / "src" / "estilos" / "tokens.css"


# ---------- color ----------
def a_lineal(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def de_lineal(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def oklch_a_lineal(L: float, C: float, h: float) -> tuple[float, float, float]:
    a = C * math.cos(math.radians(h))
    b = C * math.sin(math.radians(h))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )


def en_gamut(rgb: tuple[float, float, float], e: float = 1e-6) -> bool:
    return all(-e <= x <= 1 + e for x in rgb)


def clamp_croma(L: float, C: float, h: float) -> float:
    """Mantiene L y h; baja C hasta entrar en sRGB (bisección, 24 iteraciones)."""
    if en_gamut(oklch_a_lineal(L, C, h)):
        return C
    lo, hi = 0.0, C
    for _ in range(24):
        mid = (lo + hi) / 2
        if en_gamut(oklch_a_lineal(L, mid, h)):
            lo = mid
        else:
            hi = mid
    return lo


def a_hex(L: float, C: float, h: float) -> tuple[str, float]:
    C2 = clamp_croma(L, C, h)
    rgb = oklch_a_lineal(L, C2, h)
    v = [round(de_lineal(x) * 255) for x in rgb]
    return "#%02x%02x%02x" % tuple(v), C2


def hex_a_oklch(hx: str) -> tuple[float, float, float]:
    h = hx.lstrip("#")
    r, g, b = (a_lineal(int(h[i : i + 2], 16) / 255) for i in (0, 2, 4))
    l_ = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m_ = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s_ = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    A = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    B = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360


def lum(hx: str) -> float:
    h = hx.lstrip("#")
    r, g, b = (a_lineal(int(h[i : i + 2], 16) / 255) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ---------- definición de escalas ----------
PASO = 0.002  # resolución de la búsqueda de L
MODOS = ("claro", "oscuro")

# Escaleras de L de los pasos 1 a 7 (los demás se resuelven)
GRIS_L = {
    "claro": [0.995, 0.972, 0.950, 0.930, 0.908, 0.885, 0.820],
    "oscuro": [0.160, 0.232, 0.282, 0.318, 0.352, 0.400, 0.480],
}
# gris: croma absoluto por paso (tinte azul leve), matiz 255
GRIS_C = {
    "claro": [0.002, 0.004, 0.006, 0.008, 0.010, 0.012, 0.014, 0.015, 0.016, 0.016, 0.015, 0.012],
    "oscuro": [0.008, 0.010, 0.012, 0.014, 0.016, 0.018, 0.020, 0.020, 0.019, 0.017, 0.012, 0.005],
}
GRIS_H = 255.0

COL_L = {
    "claro": [0.992, 0.978, 0.955, 0.930, 0.900, 0.865, 0.815, 0.745],
    "oscuro": [0.170, 0.200, 0.245, 0.285, 0.325, 0.375, 0.445, 0.530],
}
COL_F = {  # factores de croma sobre C9, pasos 1..12
    "claro": [0.04, 0.10, 0.22, 0.35, 0.47, 0.58, 0.72, 0.88, 1.00, 1.00, 0.90, 0.32],
    "oscuro": [0.10, 0.16, 0.30, 0.42, 0.54, 0.66, 0.80, 0.94, 1.00, 1.00, 0.90, 0.22],
}
# objetivos de contraste (mínimo medido sobre hex)
OBJ = {
    "gris": {
        "claro": dict(p8=3.15, p10=4.9, p11=7.8, p12=14.0),
        "oscuro": dict(p8=3.15, p10=4.9, p11=8.0, p12=12.5),
    },
    "color": {
        "claro": dict(p9=3.1, p11=5.2, p12=10.0),
        "oscuro": dict(p9=3.1, p11=6.0, p12=11.0),
    },
}


def _buscar(f_ok, inicio: float, fin: float) -> float:
    """Recorre L desde `inicio` hacia `fin` en pasos de PASO; devuelve el primer L donde f_ok es verdadero."""
    n = int(abs(fin - inicio) / PASO) + 1
    sgn = 1 if fin > inicio else -1
    for i in range(n + 1):
        L = inicio + sgn * i * PASO
        if f_ok(L):
            return round(L, 3)
    raise ValueError("sin solución: no se relaja el objetivo")


def escala_gris(modo: str) -> list[dict]:
    L: list = list(GRIS_L[modo]) + [None] * 5
    C, h = GRIS_C[modo], GRIS_H
    hx: dict[int, str] = {}
    for i in range(7):
        hx[i + 1] = a_hex(L[i], C[i], h)[0]
    fondos = [hx[1], hx[2], hx[3]]
    claro = modo == "claro"

    def peor(c: str) -> float:
        return min(contraste(c, f) for f in fondos)

    def paso(i: int, objetivo: float, desde: float, hasta: float) -> float:
        return _buscar(lambda lum_: peor(a_hex(lum_, C[i - 1], h)[0]) >= objetivo, desde, hasta)

    o = OBJ["gris"][modo]
    if claro:
        L[7] = paso(8, o["p8"], 0.80, 0.30)
        L[9] = paso(10, o["p10"], L[7], 0.10)
        L[10] = paso(11, o["p11"], L[9], 0.05)
        L[11] = paso(12, o["p12"], L[10], 0.0)
    else:
        L[7] = paso(8, o["p8"], 0.47, 0.95)
        L[9] = paso(10, o["p10"], L[7], 0.98)
        L[10] = paso(11, o["p11"], L[9], 0.99)
        L[11] = paso(12, o["p12"], L[10], 1.0)
    L[8] = round((L[7] + L[9]) / 2, 3)
    out = []
    for i in range(12):
        hexa, c2 = a_hex(L[i], C[i], h)
        out.append(dict(paso=i + 1, L=L[i], C=round(c2, 4), h=h, hex=hexa))
    return out


def escala_color(
    modo: str,
    h: float,
    c9: float,
    l9_semilla: float,
    gris: list[dict],
    blanco_texto: float | None = None,
    ancla_hex: str | None = None,
) -> list[dict]:
    """Escala cromática. `ancla_hex` fija el paso 9 (series); `blanco_texto` exige contraste del blanco sobre 9 y 10."""
    claro = modo == "claro"
    g = {r["paso"]: r["hex"] for r in gris}
    fondos = [g[1], g[2], g[3]]
    o = OBJ["color"][modo]
    L: list = [None] * 12
    if ancla_hex:
        L9, c9, h = hex_a_oklch(ancla_hex)
        hex9 = ancla_hex
    else:
        L9 = l9_semilla

        def ok(lum_: float) -> bool:
            hx = a_hex(lum_, c9, h)[0]
            return min(contraste(hx, f) for f in fondos[:2]) >= o["p9"] and (
                blanco_texto is None or contraste("#ffffff", hx) >= blanco_texto
            )

        # desde la semilla hacia el lado que mejora el contraste con el fondo
        if not ok(L9):
            L9 = _buscar(ok, L9, 0.30 if claro else 0.95)
        hex9 = a_hex(L9, c9, h)[0]
    L[8] = L9
    L[9] = L9 + (-0.045 if claro else 0.040)
    if blanco_texto is not None and not claro:
        L[9] = _buscar(lambda lum_: contraste("#ffffff", a_hex(lum_, c9, h)[0]) >= 4.6, L[9], L9)
    f = COL_F[modo]
    for i in range(8):
        base = COL_L[modo][i]
        if i >= 5:  # pasos 6 a 8: nunca más cerca del 9 que 0,03 por paso (anclas muy claras u oscuras)
            base = min(0.97, max(base, L9 + 0.03 * (8 - i + 1))) if claro else min(base, L9 - 0.03 * (8 - i + 1))
        L[i] = base
    hexes: dict[int, str] = {}
    for i in range(10):
        if i == 8:
            hexes[9] = hex9
            continue
        hexes[i + 1] = a_hex(L[i], c9 * f[i], h)[0]
    refs = fondos + [hexes[3], hexes[4]]

    def peor(c: str) -> float:
        return min(contraste(c, r) for r in refs)

    if claro:
        L[10] = _buscar(lambda lum_: peor(a_hex(lum_, c9 * f[10], h)[0]) >= o["p11"], L9 - 0.05, 0.05)
        L[11] = _buscar(lambda lum_: peor(a_hex(lum_, c9 * f[11], h)[0]) >= o["p12"], L[10], 0.0)
    else:
        L[10] = _buscar(lambda lum_: peor(a_hex(lum_, c9 * f[10], h)[0]) >= o["p11"], L9 + 0.05, 0.99)
        L[11] = _buscar(lambda lum_: peor(a_hex(lum_, c9 * f[11], h)[0]) >= o["p12"], L[10], 1.0)
    out = []
    for i in range(12):
        if i == 8:
            hexa = hex9
            c2 = c9 if ancla_hex else clamp_croma(L9, c9, h)
        else:
            hexa, c2 = a_hex(L[i], c9 * f[i], h)
        out.append(dict(paso=i + 1, L=round(L[i], 3), C=round(c2, 4), h=round(h, 1), hex=hexa))
    return out


# ---------- escalas del sistema ----------
SEMANTICAS = {
    # nombre: (matiz, croma del paso 9, semilla L9 por modo, contraste exigido del blanco por modo)
    "azul": dict(h=262.0, c9=0.200, l9=dict(claro=0.520, oscuro=0.540), blanco=dict(claro=5.5, oscuro=4.9)),
    "verde": dict(h=155.0, c9=0.150, l9=dict(claro=0.640, oscuro=0.700), blanco=None),
    "ambar": dict(h=85.0, c9=0.150, l9=dict(claro=0.720, oscuro=0.780), blanco=None),
    "rojo": dict(h=27.0, c9=0.210, l9=dict(claro=0.590, oscuro=0.670), blanco=None),
}
# series: anclas = valores actuales (R7), paso 9 de cada modo
SERIES = {
    "serie-1": dict(nombre="azul", claro="#257de0", oscuro="#338ced"),
    "serie-2": dict(nombre="naranja", claro="#f47230", oscuro="#e76624"),
    "serie-3": dict(nombre="turquesa", claro="#00b894", oscuro="#00a888"),
    "serie-4": dict(nombre="amarillo", claro="#f2a600", oscuro="#d28e05"),
    "serie-5": dict(nombre="rosa", claro="#ee7fac", oscuro="#e24d8b"),
    "serie-6": dict(nombre="verde", claro="#008a17", oscuro="#0aac23"),
    "serie-7": dict(nombre="violeta", claro="#6a4ce2", oscuro="#9887ef"),
    "serie-8": dict(nombre="rojo", claro="#ec4647", oscuro="#eb6263"),
}
ORDEN = ["gris", "azul", "verde", "ambar", "rojo", *SERIES]


def generar() -> dict[tuple[str, str], list[dict]]:
    res: dict[tuple[str, str], list[dict]] = {}
    for modo in MODOS:
        gris = escala_gris(modo)
        res[("gris", modo)] = gris
        for n, p in SEMANTICAS.items():
            res[(n, modo)] = escala_color(
                modo,
                p["h"],
                p["c9"],
                p["l9"][modo],
                gris,
                blanco_texto=(p["blanco"][modo] if p["blanco"] else None),
            )
        for n, p in SERIES.items():
            res[(n, modo)] = escala_color(modo, 0, 0, 0, gris, ancla_hex=p[modo])
    return res


# ---------- salidas ----------
def nombre_var(escala: str, paso: int) -> str:
    """`gris`, 3 -> --gris-3; `serie-1`, 9 -> --serie-1-9."""
    return f"--{escala}-{paso}"


def lineas_primitivas(res: dict, modo: str, sangria: str = "  ") -> list[str]:
    out = []
    for esc in ORDEN:
        pasos = res[(esc, modo)]
        out.append(f"{sangria}/* {esc} */")
        # cuatro por línea no entra con prettier: una variable por línea es estable y diferenciable
        out.extend(f"{sangria}{nombre_var(esc, r['paso'])}: {r['hex']};" for r in pasos)
    return out


def regiones(res: dict) -> dict[str, str]:
    """Texto de cada región generada, con el contenido que va entre las marcas."""
    return {
        "primitivas-claro": "\n".join(lineas_primitivas(res, "claro")),
        "primitivas-oscuro": "\n".join(lineas_primitivas(res, "oscuro")),
        # en impresión, las primitivas de claro también bajo [data-tema="oscuro"] (el selector lo escribe tokens.css)
        "primitivas-impresion": "\n".join(lineas_primitivas(res, "claro", "    ")),
    }


def _marcas(nombre: str) -> tuple[str, str]:
    return f"/* @generado:inicio {nombre} */", f"/* @generado:fin {nombre} */"


def reemplazar_regiones(css: str, textos: dict[str, str]) -> str:
    for nombre, texto in textos.items():
        ini, fin = _marcas(nombre)
        patron = re.compile(rf"([ \t]*){re.escape(ini)}\n(?:.*?\n)?[ \t]*{re.escape(fin)}", re.S)
        m = patron.search(css)
        if not m:
            raise ValueError(f"Faltan las marcas de la región {nombre} en tokens.css")
        css = css[: m.start()] + f"{m.group(1)}{ini}\n{texto}\n{m.group(1)}{fin}" + css[m.end() :]
    return css


def verificar(css: str | None = None) -> list[str]:
    """Devuelve la lista de diferencias entre `tokens.css` y lo que generan las escalas (vacía si coincide)."""
    css = RUTA_TOKENS.read_text(encoding="utf-8") if css is None else css
    textos = regiones(generar())
    errores: list[str] = []
    for nombre, esperado in textos.items():
        ini, fin = _marcas(nombre)
        m = re.search(rf"{re.escape(ini)}\n((?:.*?\n)?)[ \t]*{re.escape(fin)}", css, re.S)
        if not m:
            errores.append(f"falta la región generada {nombre}")
            continue
        actual = [ln.rstrip() for ln in m.group(1).rstrip("\n").split("\n")]
        deseado = esperado.split("\n")
        if actual == deseado:
            continue
        for i, (a, d) in enumerate(zip(actual, deseado, strict=False)):
            if a.strip() != d.strip():
                errores.append(f"{nombre}: línea {i + 1}: hay `{a.strip()}` y debería haber `{d.strip()}`")
                break
        else:
            errores.append(f"{nombre}: tiene {len(actual)} líneas y debería tener {len(deseado)}")
    return errores


def tablas_md(res: dict) -> str:
    """Las tablas de 1.3 de la especificación (una por escala), para comparar a ojo o en pruebas."""
    roles = [
        "fondo",
        "fondo suave",
        "componente",
        "componente hover",
        "componente activo",
        "borde sutil",
        "borde de elemento",
        "borde fuerte / foco",
        "sólido",
        "sólido hover",
        "texto secundario",
        "texto fuerte",
    ]
    out = []
    for esc in ORDEN:
        out.append(f"#### {esc}\n")
        out.append("| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |")
        out.append("|---|---|---|---|---|---|")
        for i in range(12):
            c, o = res[(esc, "claro")][i], res[(esc, "oscuro")][i]
            out.append(
                f"| {i + 1} | {roles[i]} | {c['L']:.3f} / {c['C']:.3f} / {c['h']:.0f} | `{c['hex']}` "
                f"| {o['L']:.3f} / {o['C']:.3f} / {o['h']:.0f} | `{o['hex']}` |"
            )
        out.append("")
    return "\n".join(out)


def principal(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    grupo = ap.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--css", action="store_true", help="reescribe las primitivas en tokens.css")
    grupo.add_argument("--verificar", action="store_true", help="falla si tokens.css no coincide con lo generado")
    grupo.add_argument("--md", action="store_true", help="imprime las tablas de la especificación (1.3)")
    ap.add_argument("--ruta", type=Path, default=RUTA_TOKENS, help="tokens.css a usar (para pruebas)")
    args = ap.parse_args(argv)

    if args.md:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        print(tablas_md(generar()))
        return 0
    css = args.ruta.read_text(encoding="utf-8")
    if args.css:
        nuevo = reemplazar_regiones(css, regiones(generar()))
        if nuevo != css:
            args.ruta.write_text(nuevo, encoding="utf-8", newline="\n")
            print(f"Primitivas escritas en {args.ruta}")
        else:
            print("tokens.css ya estaba al día.")
        return 0
    errores = verificar(css)
    if errores:
        for e in errores:
            print(f"ERROR: {e}", file=sys.stderr)
        print("tokens.css no coincide con generar_escalas.py (corré --css; no edites los hex a mano).", file=sys.stderr)
        return 1
    print("Las primitivas de tokens.css coinciden con generar_escalas.py (13 escalas x 12 pasos x 2 temas).")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
