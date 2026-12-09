"""Ordenamiento dinámico por versión y selección de modelos generativos por proveedor."""

from __future__ import annotations

import re
from typing import Any

_DESCARTAR_MODELOS = (
    "embedding",
    "imagen",
    "veo",
    "tts",
    "audio",
    "aqa",
    "robotics",
    "computer-use",
    "gemma",
    "learnlm",
)
_TOKENS_INESTABLES = ("preview", "exp", "experimental", "deprecated", "legacy")
_PATRON_SNAPSHOT = re.compile(r"-(?:0\d{2}|202\d{5}|v\d+|preview-\d{2}-\d{2})$", re.IGNORECASE)
_PATRON_VER_GEMINI = re.compile(r"^gemini-(\d{1,2})(?:\.(\d{1,2}))?(?=$|-)", re.IGNORECASE)
_PATRON_VER_CLAUDE = re.compile(r"^claude-(?:[a-z]+-)?(\d{1,2})(?:[.\-](\d{1,2}))?(?=$|-)", re.IGNORECASE)
_PATRON_VER_OPENAI = re.compile(r"^(?:gpt|o)-?(\d{1,2})(?:\.(\d{1,2}))?(?=$|-|[a-z])", re.IGNORECASE)


def es_modelo_generativo(modelo_id: str) -> bool:
    low = str(modelo_id or "").lower()
    return bool(low) and not any(tok in low for tok in _DESCARTAR_MODELOS)


def _extraer_version(proveedor: str, modelo_id: str) -> tuple[int, int]:
    low = modelo_id.lower()
    patron = {
        "gemini": _PATRON_VER_GEMINI,
        "claude": _PATRON_VER_CLAUDE,
        "openai": _PATRON_VER_OPENAI,
    }.get(proveedor)
    if patron is not None:
        m = patron.match(low)
        if m:
            return int(m.group(1)), int(m.group(2) or 0)
        return (0, 0)
    gen = re.search(r"[-/](\d{1,2})(?:\.(\d{1,2}))?(?=$|[-/.])", low)
    if gen:
        return int(gen.group(1)), int(gen.group(2) or 0)
    return (0, 0)


def _rango_familia(proveedor: str, low: str) -> int:
    if proveedor == "gemini":
        if "flash-lite" in low or "-lite" in low:
            return 2
        if "flash" in low or "hydrogen" in low:
            return 0
        if "pro" in low or "neon" in low:
            return 1
        if "carbon" in low or "argon" in low:
            return 3
        return 4
    if proveedor == "claude":
        if "sonnet" in low:
            return 0
        if "opus" in low:
            return 1
        if "haiku" in low:
            return 2
        return 3
    if proveedor == "openai":
        if "mini" in low or "nano" in low:
            return 2
        if low.startswith("gpt-"):
            return 0
        return 1
    return 0


def _tiene_precio_conocido(modelo_id: str, preferidos_con_precio: set[str] | None) -> bool:
    if not preferidos_con_precio:
        return True
    if modelo_id in preferidos_con_precio:
        return True
    return any(modelo_id.startswith(f"{pref}-") for pref in preferidos_con_precio)


def clave_orden_modelo(
    proveedor: str,
    modelo_id: str,
    *,
    preferidos_con_precio: set[str] | None = None,
) -> tuple[Any, ...]:
    """Clave de ordenamiento: con precio > con versión > estable > versión descendente > familia."""
    low = str(modelo_id or "").strip().lower()
    major, minor = _extraer_version(proveedor, low)
    sin_version = 0 if major > 0 else 1
    es_latest = 1 if low.endswith("-latest") else 0
    inestable = 1 if any(tok in low for tok in _TOKENS_INESTABLES) else 0
    es_snapshot = 1 if _PATRON_SNAPSHOT.search(low) else 0
    familia = _rango_familia(proveedor, low)
    sin_precio = 0 if _tiene_precio_conocido(modelo_id, preferidos_con_precio) else 1
    return (
        sin_precio,
        sin_version,
        inestable,
        es_latest,
        -major,
        -minor,
        familia,
        es_snapshot,
        low,
    )


def ordenar_modelos_proveedor(
    proveedor: str,
    ids: list[str],
    *,
    preferidos_con_precio: set[str] | None = None,
) -> list[str]:
    """Ordena IDs de modelos por vigencia y estabilidad, preservando compatibilidad cuando no hay versión."""
    vistos: list[str] = []
    vistos_set: set[str] = set()
    for raw in ids:
        limpio = str(raw or "").strip()
        if limpio and limpio not in vistos_set:
            vistos.append(limpio)
            vistos_set.add(limpio)
    if not vistos:
        return []
    generativos = [m for m in vistos if es_modelo_generativo(m)]
    elegibles = generativos or vistos
    return sorted(
        elegibles,
        key=lambda m: clave_orden_modelo(proveedor, m, preferidos_con_precio=preferidos_con_precio),
    )


def elegir_modelo_disponible(
    proveedor: str,
    modelo_actual: str | None,
    disponibles: list[str],
    *,
    preferidos_con_precio: set[str] | None = None,
) -> str | None:
    """Devuelve `modelo_actual` si existe en `disponibles`, o el modelo vigente más reciente."""
    limpios = [str(m).strip() for m in disponibles if str(m).strip()]
    if not limpios:
        return modelo_actual
    if modelo_actual and modelo_actual in limpios:
        return modelo_actual
    ordenados = ordenar_modelos_proveedor(proveedor, limpios, preferidos_con_precio=preferidos_con_precio)
    return ordenados[0] if ordenados else limpios[0]
