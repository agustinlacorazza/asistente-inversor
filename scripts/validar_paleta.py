"""Valida los tokens de interfaz/src/estilos/tokens.css (reglas V1 a V12 de G26) y la paleta categórica.

Uso:
    uv run python scripts/validar_paleta.py
    uv run python scripts/validar_paleta.py --actualizar-baseline   # trinquete de cajas (V10): solo puede bajar
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import generar_escalas  # noqa: E402
import reglas_fuentes  # noqa: E402
from css_tokens import HEX, Hoja, contraste_hex, parsear, resolver_todo, temas  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]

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


SUPERFICIES = ("--superficie", "--plano", "--elevado", "--hundido")

# Id, texto o color, fondos contra los que se mide, mínimo (WCAG 2.x sobre el hex resuelto). G26 1.4.
CONTRASTES = (
    ("K1", "--texto", SUPERFICIES, 7.0),
    ("K2", "--texto-2", SUPERFICIES, 4.5),
    ("K3", "--texto-3", SUPERFICIES, 4.5),
    ("K4", "--texto-2", SUPERFICIES, 7.0),
    ("K5", "--borde-campo", SUPERFICIES, 3.0),
    ("K6", "--acento", SUPERFICIES, 4.5),
    ("K7", "--primario-texto", ("--primario-fondo",), 4.5),
    ("K8", "--primario-texto", ("--primario-hover",), 4.5),
    ("K9", "--primario-fondo", ("--superficie",), 3.0),
    ("K10", "--positivo", ("--positivo-fondo", *SUPERFICIES), 4.5),
    ("K11", "--cautela", ("--cautela-fondo", *SUPERFICIES), 4.5),
    ("K12", "--negativo", ("--negativo-fondo", *SUPERFICIES), 4.5),
    ("K13", "--info", ("--info-fondo", *SUPERFICIES), 4.5),
    ("K14", "--neutral", ("--neutral-fondo", *SUPERFICIES), 4.5),
    ("K15", "--gris1", ("--superficie",), 3.0),
)


def _mismo(valor: str) -> tuple[str, str]:
    return (valor, valor)


def _estado(nombre: str) -> dict[str, tuple[str, str]]:
    escala = ESTADOS[nombre]
    return {
        f"--{nombre}": _mismo(f"var(--{escala}-11)"),
        f"--{nombre}-fondo": _mismo(f"var(--{escala}-3)"),
        f"--{nombre}-borde": _mismo(f"var(--{escala}-7)"),
    }


ESTADOS = {"positivo": "verde", "cautela": "ambar", "negativo": "rojo", "info": "azul", "neutral": "gris"}

# Tabla 2.1 de la especificación: token -> (valor crudo en claro, valor crudo en oscuro)
SEMANTICOS: dict[str, tuple[str, str]] = {
    "--plano": ("var(--gris-2)", "var(--gris-1)"),
    "--superficie": ("var(--gris-1)", "var(--gris-2)"),
    "--elevado": _mismo("var(--gris-3)"),
    "--hundido": ("var(--gris-2)", "var(--gris-1)"),
    "--hover": _mismo("var(--gris-4)"),
    "--hover-elevado": _mismo("var(--gris-5)"),
    "--borde": _mismo("var(--gris-6)"),
    "--borde-fuerte": _mismo("var(--gris-7)"),
    "--borde-campo": _mismo("var(--gris-8)"),
    "--borde-tarjeta": ("var(--gris-6)", "transparent"),
    "--texto": _mismo("var(--gris-12)"),
    "--texto-2": _mismo("var(--gris-11)"),
    "--texto-3": _mismo("var(--gris-10)"),
    "--primario-fondo": _mismo("var(--azul-9)"),
    "--primario-hover": _mismo("var(--azul-10)"),
    "--primario-texto": _mismo("#ffffff"),
    "--acento": _mismo("var(--azul-11)"),
    "--scrim": ("rgb(29 33 38 / 0.45)", "rgb(5 7 10 / 0.72)"),
    "--gris1": _mismo("var(--gris-9)"),
    "--gris2": _mismo("var(--gris-7)"),
    **{k: v for n in ESTADOS for k, v in _estado(n).items()},
    **{f"--s{n}": _mismo(f"var(--serie-{n}-9)") for n in range(1, 9)},
}

# Tabla 6.1: token -> (cómoda, compacta)
DENSIDAD = {
    "--esp-tarjeta": ("20px", "16px"),
    "--esp-tarjeta-metrica": ("16px", "12px"),
    "--esp-celda-y": ("8px", "4px"),
    "--esp-celda-x": ("12px", "8px"),
    "--alto-fila": ("40px", "32px"),
    "--alto-fila-lista": ("56px", "48px"),
    "--gap-grilla": ("16px", "12px"),
    "--gap-seccion": ("24px", "16px"),
}


def _hex(res: dict[str, str], token: str) -> str | None:
    v = res.get(token)
    return v.lower() if v and HEX.match(v) else None


def v1_escalas(css: str, res: dict[str, dict[str, str]]) -> list[str]:
    errores = [f"V1: {e}" for e in generar_escalas.verificar(css)]
    for tema in ("claro", "oscuro"):
        for esc in generar_escalas.ORDEN:
            for paso in range(1, 13):
                if _hex(res[tema], generar_escalas.nombre_var(esc, paso)) is None:
                    errores.append(f"V1: falta {generar_escalas.nombre_var(esc, paso)} en el tema {tema}")
    return errores


def v2_contrastes(res: dict[str, dict[str, str]]) -> tuple[list[str], list[str]]:
    errores, informe = [], []
    for kid, texto, fondos, minimo in CONTRASTES:
        medidas = {}
        for tema in ("claro", "oscuro"):
            t = _hex(res[tema], texto)
            peor = None
            for f in fondos:
                fx = _hex(res[tema], f)
                if t is None or fx is None:
                    errores.append(f"V2: {kid}: {texto} o {f} no resuelve a un hex en el tema {tema}")
                    continue
                cr = contraste_hex(t, fx)
                peor = cr if peor is None else min(peor, cr)
                if cr < minimo:
                    errores.append(f"V2: {kid}: {texto} sobre {f} en {tema}: {cr:.2f}:1 (mínimo {minimo}:1)")
            medidas[tema] = peor
        informe.append(
            f"{kid} {texto} sobre {'+'.join(f.removeprefix('--') for f in fondos[:2])}"
            f"{'…' if len(fondos) > 2 else ''}: claro {medidas['claro'] or 0:.2f} "
            f"/ oscuro {medidas['oscuro'] or 0:.2f} (mín {minimo})"
        )
    return errores, informe


def v3_semanticos(crudos: dict[str, dict[str, str]], res: dict[str, dict[str, str]]) -> list[str]:
    errores = []
    for token, (claro, oscuro) in SEMANTICOS.items():
        for tema, esperado in (("claro", claro), ("oscuro", oscuro)):
            actual = crudos[tema].get(token)
            if actual is None:
                errores.append(f"V3: falta {token} en el tema {tema}")
            elif actual != esperado:
                errores.append(f"V3: {token} en {tema} es `{actual}` y debería ser `{esperado}`")
            elif esperado.startswith("var(") and _hex(res[tema], token) is None:
                errores.append(f"V3: {token} en {tema} no resuelve a un hex")
        # en impresión, siempre el tema claro (también al imprimir desde oscuro)
        if res["impresion"].get(token) != res["claro"].get(token):
            errores.append(f"V3: {token} en impresión es `{res['impresion'].get(token)}` y debería ser el de claro")
    for token in ("--sombra-flotante", "--sombra-1", "--sombra-2"):
        for tema in ("claro", "oscuro"):
            if token not in crudos[tema]:
                errores.append(f"V3: falta {token} en el tema {tema}")
    return errores


def v9_niveles(res: dict[str, dict[str, str]]) -> tuple[list[str], list[str]]:
    errores, informe = [], []
    pares = (
        ("K16", "--superficie", "--plano", 1.12, ("oscuro",)),
        ("K17", "--elevado", "--superficie", 1.12, ("oscuro",)),
        ("K18", "--borde", "--superficie", 1.3, ("claro", "oscuro")),
        ("K19", "--hover", "--superficie", 1.15, ("claro", "oscuro")),
    )
    for kid, a, b, minimo, donde in pares:
        medidas = {}
        for tema in ("claro", "oscuro"):
            ha, hb = _hex(res[tema], a), _hex(res[tema], b)
            if ha is None or hb is None:
                errores.append(f"V9: {kid}: {a} o {b} no resuelve a un hex en {tema}")
                continue
            medidas[tema] = contraste_hex(ha, hb)
            if tema in donde and medidas[tema] < minimo:
                errores.append(f"V9: {kid}: {a} contra {b} en {tema}: {medidas[tema]:.2f} (mínimo {minimo})")
        informe.append(
            f"{kid} {a} contra {b}: claro {medidas.get('claro', 0):.2f} / oscuro {medidas.get('oscuro', 0):.2f} "
            f"(mín {minimo} en {'+'.join(donde)})"
        )
    return errores, informe


def v12_densidad(hoja: Hoja) -> list[str]:
    errores = []
    cmd, cmp_ = hoja.decl(":root"), hoja.decl('[data-densidad="compacta"]')
    for token, (comoda, compacta) in DENSIDAD.items():
        if cmd.get(token) != comoda:
            errores.append(f"V12: {token} en :root es `{cmd.get(token)}` y debería ser `{comoda}`")
        if cmp_.get(token) != compacta:
            errores.append(
                f'V12: {token} en [data-densidad="compacta"] es `{cmp_.get(token)}` y debería ser `{compacta}`'
            )
    m = re.match(r"(\d+)px$", cmp_.get("--alto-fila", ""))
    if not m or int(m.group(1)) < 32:
        errores.append("V12: --alto-fila en compacta nunca baja de 32px")
    return errores


# ---------- V8: paleta categórica (series) ----------
def _graficos_tienen_tabla(raiz: Path) -> bool:
    carpeta = raiz / "interfaz" / "src" / "graficos"
    if not carpeta.exists():
        return False
    return any("Ver como tabla" in a.read_text(encoding="utf-8") for a in carpeta.glob("*.tsx"))


def v8_series(res: dict[str, dict[str, str]], con_tabla: bool) -> tuple[list[str], list[str]]:
    errores, informe = [], []
    for nombre in ("claro", "oscuro"):
        tokens = res[nombre]
        hexes = [_hex(tokens, r) for r in RANURAS]
        superficie_hex = _hex(tokens, "--superficie")
        if superficie_hex is None or any(h is None for h in hexes):
            errores.append(f"V8: {nombre}: las series o la superficie no resuelven a un hex")
            continue
        superficie = _hex_a_rgb_lineal(superficie_hex)
        colores = [_hex_a_rgb_lineal(h) for h in hexes if h]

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
        contrastes = {r: _contraste(_hex_a_rgb_lineal(h), superficie) for r, h in zip(RANURAS, hexes, strict=True) if h}
        bajos = {r: cr for r, cr in contrastes.items() if cr < 3.0}

        informe.append(
            f"[{nombre}] adj_sin={min(adj_sin):.2f} todos_sin={min(todos_sin):.2f} "
            f"peor_adj_protan_deutan={peor_rg_adj:.2f} "
            f"(protan={min_adj_cvd['protan']:.2f}, deutan={min_adj_cvd['deutan']:.2f}, "
            f"tritan={min_adj_cvd['tritan']:.2f}, peor_cvd={peor_cvd_adj:.2f}) "
            f"todos_cvd_min={min(min_todos_cvd.values()):.2f}"
        )
        if bajos:
            detalle = ", ".join(f"{r}={cr:.2f}:1" for r, cr in bajos.items())
            informe.append(f"[{nombre}] contrastes < 3:1 ({detalle}); Ver como tabla={con_tabla}")

        if min(adj_sin) < 15.0:
            errores.append(f"V8: {nombre}: par adyacente sin daltonismo < 15 ({min(adj_sin):.2f})")
        if peor_rg_adj < 8.0:
            errores.append(f"V8: {nombre}: par adyacente protan/deutan < 8 ({peor_rg_adj:.2f})")
        if bajos and not con_tabla:
            errores.append(f"V8: {nombre}: tonos < 3:1 sin 'Ver como tabla' disponible")
    return errores, informe


def validar(raiz: Path = RAIZ, ruta_baseline: Path | None = None) -> tuple[list[str], list[str], list[str]]:
    """Corre V1 a V12. Devuelve (errores, avisos, informe)."""
    ruta_tokens = raiz / "interfaz" / "src" / "estilos" / "tokens.css"
    ruta_baseline = ruta_baseline or raiz / "scripts" / "baseline_cajas.json"
    if not ruta_tokens.exists():
        return [f"V3: no existe {ruta_tokens}"], [], []
    css = ruta_tokens.read_text(encoding="utf-8")
    hoja = parsear(css)
    crudos = temas(hoja)
    res = {k: resolver_todo(v) for k, v in crudos.items()}
    nombres_color = {n.removeprefix("--color-") for n in hoja.decl("@theme inline") if n.startswith("--color-")}
    definidas = {n for b in hoja.bloques for n in b.declaraciones}

    errores: list[str] = []
    informe: list[str] = []
    errores += v1_escalas(css, res)
    e2, i2 = v2_contrastes(res)
    errores += e2
    informe += i2
    errores += v3_semanticos(crudos, res)
    errores += reglas_fuentes.v4_sin_primitivas(raiz)
    errores += reglas_fuentes.v5_variables_definidas(raiz, definidas)
    errores += reglas_fuentes.v6_clases_semanticas(raiz, nombres_color)
    errores += reglas_fuentes.v7_colores_sueltos(raiz)
    e8, i8 = v8_series(res, _graficos_tienen_tabla(raiz))
    errores += e8
    informe += i8
    e9, i9 = v9_niveles(res)
    errores += e9
    informe += i9
    errores += reglas_fuentes.v10_cajas_anidadas(raiz, ruta_baseline)
    e11, avisos = reglas_fuentes.v11_tipografia(raiz)
    errores += e11
    errores += v12_densidad(hoja)
    return errores, avisos, informe


def actualizar_baseline(raiz: Path = RAIZ) -> int:
    """Trinquete de V10: escribe el conteo actual de cajas, pero nunca deja subir un archivo."""
    ruta = raiz / "scripts" / "baseline_cajas.json"
    actual = reglas_fuentes.contar_cajas(raiz)
    previo: dict[str, int] = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    if previo:
        subieron = {a: (previo.get(a, 0), n) for a, n in actual.items() if n > previo.get(a, 0)}
        if subieron:
            for a, (antes, ahora) in subieron.items():
                print(f"ERROR: {a}: {ahora} cajas, el baseline dice {antes}; el trinquete solo baja", file=sys.stderr)
            return 1
    ruta.write_text(json.dumps(actual, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"baseline_cajas.json: {sum(actual.values())} cajas en {len(actual)} archivos (antes {sum(previo.values())})."
    )
    return 0


def principal(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--actualizar-baseline", action="store_true", help="baja el baseline de cajas (V10); nunca lo sube")
    ap.add_argument("--raiz", type=Path, default=RAIZ, help="raíz del proyecto (para pruebas)")
    args = ap.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    if args.actualizar_baseline:
        return actualizar_baseline(args.raiz)
    errores, avisos, informe = validar(args.raiz)
    for linea in informe:
        print(linea)
    for a in avisos:
        print(f"AVISO: {a}")
    if errores:
        for e in errores:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print("Paleta validada correctamente (V1 a V12).")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
