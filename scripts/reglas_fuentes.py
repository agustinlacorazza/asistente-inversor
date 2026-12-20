"""Reglas de `validar_paleta.py` que miran el código de la interfaz (V4 a V7, V10 y V11).

Cada regla devuelve una lista de mensajes de error (vacía si pasa). Solo biblioteca estándar.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

PRIMITIVAS = r"(?:gris|azul|verde|ambar|rojo|serie)"
USOS_COLOR = r"(?:bg|text|border|ring|fill|stroke|divide|outline|from|to|via)"
FAMILIAS = "plano|superficie|elevado|hundido|hover|borde|texto|primario|acento|positivo|cautela|negativo|info|neutral"
TAMANOS_PERMITIDOS = {12, 13, 14, 16, 22, 24, 28, 32}

# Contenedores que son su propia superficie, popovers, diálogos y controles (G26 §3.4): no cuentan para V10.
ESTRUCTURALES = (
    "ui/Tarjeta.tsx",
    "ui/Tabla.tsx",
    "ui/Esqueleto.tsx",
    "ui/EstadoVacio.tsx",
    "ui/EstadoError.tsx",
    "graficos/MarcoGrafico.tsx",
    "pantallas/decidir/TarjetaMetrica.tsx",
    "dominio/KpiCard.tsx",
    "main.tsx",
    # diálogos, popovers, avisos y controles de formulario (flotan o son un control, no una caja de contenido)
    "ui/Dialogo.tsx",
    "ui/PanelLateral.tsx",
    "ui/Popover.tsx",
    "ui/Globo.tsx",
    "ui/Aviso.tsx",
    "ui/Selector.tsx",
    "ui/MultiSelectorPanel.tsx",
    "ui/PaletaComandos.tsx",
    "ui/ControlesFormulario.tsx",
    "ui/Segmentado.tsx",
)
ESTRUCTURALES_PREFIJOS = ("rutas/Muestrario",)  # el muestrario muestra a propósito el contraejemplo

_CADENA = re.compile(r"\"[^\"\n]*\"|'[^'\n]*'|`[^`]*`")


def archivos_src(raiz: Path, extensiones: tuple[str, ...] = (".ts", ".tsx", ".css")) -> list[Path]:
    base = raiz / "interfaz" / "src"
    if not base.exists():
        return []
    return sorted(p for p in base.rglob("*") if p.suffix in extensiones and p.is_file())


def _rel(raiz: Path, p: Path) -> str:
    return p.relative_to(raiz / "interfaz" / "src").as_posix()


def _es_tokens(raiz: Path, p: Path) -> bool:
    return _rel(raiz, p) == "estilos/tokens.css"


def _linea(texto: str, pos: int) -> int:
    return texto.count("\n", 0, pos) + 1


def _lineas_sin_comentarios(texto: str) -> str:
    """Reemplaza comentarios `//`, `/* */` y `{/* */}` por espacios (conserva los saltos de línea)."""
    texto = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), texto, flags=re.S)
    return re.sub(
        r"(?m)(^|\s)//[^\n]*", lambda m: m.group(1) + re.sub(r"[^\n]", " ", m.group(0)[len(m.group(1)) :]), texto
    )


# ---------- V4 ----------
def v4_sin_primitivas(raiz: Path) -> list[str]:
    var = re.compile(rf"var\(\s*--{PRIMITIVAS}-\d")
    clase = re.compile(rf"(?<![\w-]){USOS_COLOR}-{PRIMITIVAS}-\d")
    out = []
    for p in archivos_src(raiz):
        if _es_tokens(raiz, p):
            continue
        t = p.read_text(encoding="utf-8")
        for rx in (var, clase):
            for m in rx.finditer(t):
                out.append(
                    f"V4: {_rel(raiz, p)}:{_linea(t, m.start())}: usa la primitiva `{m.group(0)}`; "
                    "usá un token semántico"
                )
    return out


# ---------- V5 ----------
def v5_variables_definidas(raiz: Path, definidas: set[str]) -> list[str]:
    usos = re.compile(r"var\(\s*(--[a-zA-Z0-9_-]+)")
    locales = re.compile(r"""(["'`])(--[a-zA-Z0-9_-]+)\1\s*:""")
    texto = {p: p.read_text(encoding="utf-8") for p in archivos_src(raiz)}
    propias = set(definidas)
    for t in texto.values():
        propias.update(m.group(2) for m in locales.finditer(t))
        propias.update(re.findall(r"(?<![\w-])(--[a-zA-Z0-9_-]+)\s*:", t))
    out = []
    for p, t in texto.items():
        for m in usos.finditer(t):
            nombre = m.group(1)
            if nombre.startswith(("--radix-", "--tw-")) or nombre == "--spacing" or nombre in propias:
                continue
            out.append(f"V5: {_rel(raiz, p)}:{_linea(t, m.start())}: `var({nombre})` no está definido en tokens.css")
    return out


# ---------- V6 ----------
def v6_clases_semanticas(raiz: Path, nombres_color: set[str]) -> list[str]:
    """Toda clase `bg|text|border…-<familia>…` debe existir como `--color-<nombre>` en `@theme inline`."""
    rx = re.compile(rf"(?<![\w-]){USOS_COLOR}-(?P<nombre>(?:{FAMILIAS})(?:-[a-z0-9]+)*)(?:/\d+)?(?![\w-])")
    out = []
    for p in archivos_src(raiz, (".ts", ".tsx")):
        t = p.read_text(encoding="utf-8")
        for m in rx.finditer(t):
            if m.group("nombre") not in nombres_color:
                out.append(
                    f"V6: {_rel(raiz, p)}:{_linea(t, m.start())}: la clase `{m.group(0)}` no existe en @theme inline"
                )
    return out


# ---------- V7 ----------
def v7_colores_sueltos(raiz: Path) -> list[str]:
    """Sin hex ni rgb()/hsl()/oklch() fuera de tokens.css; `color-mix()` solo en CSS (tramas de base.css)."""
    hexa = re.compile(r"(?<![\w&#])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])")
    funcion = re.compile(r"(?<![\w-])(?:rgba?|hsla?|oklch|oklab)\(")
    funcion_ts = re.compile(r"(?<![\w-])(?:rgba?|hsla?|oklch|oklab|color-mix)\(")
    out = []
    for p in archivos_src(raiz):
        if _es_tokens(raiz, p):
            continue
        t = _lineas_sin_comentarios(p.read_text(encoding="utf-8"))
        for rx in (hexa, funcion if p.suffix == ".css" else funcion_ts):
            for m in rx.finditer(t):
                out.append(
                    f"V7: {_rel(raiz, p)}:{_linea(t, m.start())}: color suelto `{m.group(0)}`; solo en tokens.css"
                )
    return out


# ---------- V10 ----------
def _es_estructural(rel: str) -> bool:
    return rel in ESTRUCTURALES or rel.startswith(ESTRUCTURALES_PREFIJOS)


def contar_cajas(raiz: Path) -> dict[str, int]:
    """Cadenas con `rounded` + `border` + `border-borde…` + `bg-(superficie|hundido|elevado)`, por archivo."""
    rounded = re.compile(r"(?<![\w-])rounded")
    borde = re.compile(r"(?<![\w:-])border(?![\w-])")
    color_borde = re.compile(r"(?<![\w-])border-borde(?:-fuerte|-tarjeta|-campo)?(?![\w-])")
    fondo = re.compile(r"(?<![\w-])bg-(?:superficie|hundido|elevado)(?![\w-])")
    cuentas: dict[str, int] = {}
    for p in archivos_src(raiz, (".tsx",)):
        rel = _rel(raiz, p)
        if _es_estructural(rel) or p.name.endswith(".test.tsx"):
            continue
        n = sum(
            1
            for m in _CADENA.finditer(p.read_text(encoding="utf-8"))
            if rounded.search(m.group(0))
            and borde.search(m.group(0))
            and color_borde.search(m.group(0))
            and fondo.search(m.group(0))
        )
        if n:
            cuentas[rel] = n
    return dict(sorted(cuentas.items()))


def v10_cajas_anidadas(raiz: Path, ruta_baseline: Path) -> list[str]:
    if not ruta_baseline.exists():
        return [f"V10: falta {ruta_baseline.name} (corré `validar_paleta.py --actualizar-baseline` una vez)"]
    baseline: dict[str, int] = json.loads(ruta_baseline.read_text(encoding="utf-8"))
    out = []
    for rel, n in contar_cajas(raiz).items():
        tope = baseline.get(rel, 0)
        if n > tope:
            out.append(f"V10: {rel}: {n} caja(s) con borde y fondo propios (el tope es {tope}); solo puede bajar")
    return out


# ---------- V11 ----------
def v11_tipografia(raiz: Path) -> tuple[list[str], list[str]]:
    tam = re.compile(r"(?<![\w-])text-\[(\d+(?:\.\d+)?)px\]")
    peso = re.compile(r"(?<![\w-])font-(?:bold|extrabold|black|thin|extralight|light)(?![\w-])")
    errores = []
    for p in archivos_src(raiz, (".ts", ".tsx")):
        t = p.read_text(encoding="utf-8")
        for m in tam.finditer(t):
            if float(m.group(1)) not in TAMANOS_PERMITIDOS:
                errores.append(
                    f"V11: {_rel(raiz, p)}:{_linea(t, m.start())}: `{m.group(0)}` "
                    f"fuera de la escala {sorted(TAMANOS_PERMITIDOS)}"
                )
        for m in peso.finditer(t):
            errores.append(
                f"V11: {_rel(raiz, p)}:{_linea(t, m.start())}: peso `{m.group(0)}` no permitido (400, 500, 600)"
            )
    avisos = []
    fuentes = raiz / "interfaz" / "public" / "fuentes"
    if not list(fuentes.glob("*.woff2")):
        avisos.append(
            "V11 (aviso): faltan interfaz/public/fuentes/*.woff2 (Inter y JetBrains Mono); "
            "sigue el respaldo Segoe UI hasta que la persona autorice la descarga"
        )
    return errores, avisos
