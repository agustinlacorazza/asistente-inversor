"""Pruebas de _normalizar_tarea en analisis_ia."""

from __future__ import annotations

import pytest
from inversor.aplicacion.analisis_ia import _normalizar_tarea
from inversor.aplicacion.ia import _TAREA_POR_ROL
from inversor.aplicacion.modelos_ia import TipoTarea


@pytest.mark.parametrize("rol", list(_TAREA_POR_ROL.keys()))
def test_normalizar_tarea_devuelve_valor_valido(rol: str) -> None:
    """Para cada rol de _TAREA_POR_ROL, el resultado es un valor de TipoTarea."""
    resultado = _normalizar_tarea(rol)
    valores_validos = {t.value for t in TipoTarea}
    assert resultado in valores_validos


def test_planes_da_explicar_planes() -> None:
    assert _normalizar_tarea("planes") == "explicar_planes"


def test_redactor_resumen_da_redactor() -> None:
    assert _normalizar_tarea("redactor_resumen") == "redactor"


def test_valor_desconocido_igual() -> None:
    assert _normalizar_tarea("no_existe") == "no_existe"
