"""Lectura de `tokens.css`: bloques por selector, temas resueltos (claro, oscuro, impresión) y contraste.

Lo usan `validar_paleta.py` y sus pruebas. Solo biblioteca estándar. No ejecuta nada: es un lector.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from generar_escalas import a_lineal

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
VAR = re.compile(r"var\(\s*(--[a-zA-Z0-9_-]+)\s*(?:,[^()]*)?\)")


@dataclass
class Bloque:
    selector: str
    declaraciones: dict[str, str]
    en_media: str | None = None  # `print`, etc.; None si está al nivel superior
    orden: int = 0


@dataclass
class Hoja:
    bloques: list[Bloque] = field(default_factory=list)

    def decl(self, selector: str, en_media: str | None = None) -> dict[str, str]:
        """Fusiona (en orden) las declaraciones de todos los bloques con ese selector exacto."""
        fusion: dict[str, str] = {}
        for b in self.bloques:
            if _norm(b.selector) == _norm(selector) and b.en_media == en_media:
                fusion.update(b.declaraciones)
        return fusion


def _norm(selector: str) -> str:
    return re.sub(r"\s+", " ", selector.strip())


def _sin_comentarios(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _declaraciones(cuerpo: str) -> dict[str, str]:
    out: dict[str, str] = {}
    profundidad = 0
    actual: list[str] = []
    partes: list[str] = []
    for ch in cuerpo:
        if ch == "(":
            profundidad += 1
        elif ch == ")":
            profundidad -= 1
        if ch == ";" and profundidad == 0:
            partes.append("".join(actual))
            actual = []
        else:
            actual.append(ch)
    partes.append("".join(actual))
    for parte in partes:
        if ":" not in parte:
            continue
        nombre, _, valor = parte.partition(":")
        nombre = nombre.strip()
        if nombre.startswith("--"):
            out[nombre] = re.sub(r"\s+", " ", valor.strip())
    return out


def _parsear(css: str, en_media: str | None, hoja: Hoja) -> None:
    i, n = 0, len(css)
    inicio = 0
    while i < n:
        ch = css[i]
        if ch == ";":
            inicio = i + 1  # `@import ...;`
        elif ch == "{":
            profundidad, j = 1, i + 1
            while j < n and profundidad:
                profundidad += {"{": 1, "}": -1}.get(css[j], 0)
                j += 1
            prelude = css[inicio:i].strip()
            cuerpo = css[i + 1 : j - 1]
            if prelude.startswith("@media"):
                _parsear(cuerpo, prelude.removeprefix("@media").strip(), hoja)
            elif prelude and not prelude.startswith("@keyframes"):
                hoja.bloques.append(Bloque(prelude, _declaraciones(cuerpo), en_media, len(hoja.bloques)))
            i, inicio = j, j
            continue
        i += 1


def parsear(css: str) -> Hoja:
    hoja = Hoja()
    _parsear(_sin_comentarios(css), None, hoja)
    return hoja


def temas(hoja: Hoja) -> dict[str, dict[str, str]]:
    """Declaraciones crudas por tema: claro (`:root`), oscuro (claro + oscuro) e impresión (oscuro + bloque print)."""
    claro = hoja.decl(":root")
    oscuro = {**claro, **hoja.decl('[data-tema="oscuro"]')}
    impresion = {**oscuro, **hoja.decl(':root, [data-tema="oscuro"]', "print")}
    compacta = {**claro, **hoja.decl('[data-densidad="compacta"]')}
    return {"claro": claro, "oscuro": oscuro, "impresion": impresion, "compacta": compacta}


def resolver(valor: str, mapa: dict[str, str], _vistos: tuple[str, ...] = ()) -> str:
    """Sigue `var(--x)` hasta un literal. Una variable que no existe o un ciclo dejan el `var(...)` sin resolver."""

    def sustituir(m: re.Match[str]) -> str:
        nombre = m.group(1)
        if nombre in _vistos or nombre not in mapa:
            return m.group(0)
        return resolver(mapa[nombre], mapa, (*_vistos, nombre))

    return VAR.sub(sustituir, valor)


def resolver_todo(mapa: dict[str, str]) -> dict[str, str]:
    return {k: resolver(v, mapa, (k,)) for k, v in mapa.items()}


# ---------- contraste (WCAG 2.x sobre el hex) ----------
def luminancia_hex(hx: str) -> float:
    h = hx.lstrip("#")
    r, g, b = (a_lineal(int(h[i : i + 2], 16) / 255) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste_hex(a: str, b: str) -> float:
    l1, l2 = sorted((luminancia_hex(a), luminancia_hex(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)
