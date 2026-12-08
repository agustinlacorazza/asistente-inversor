"""Prueba opcional con red real (excluida de verificar.ps1 vía `-m 'not red'`)."""

from __future__ import annotations

from datetime import date

import pytest
from inversor.adaptadores.fuentes import dolarapi
from inversor.adaptadores.fuentes.http import ClienteHttp


@pytest.mark.red
def test_red_real_dolarapi_opcional():
    cliente = ClienteHttp(espera_base=0.5)
    try:
        cot = dolarapi.dolares_hoy(cliente=cliente)
        assert isinstance(cot, dict)
        assert date.today().year >= 2026
    finally:
        cliente.cerrar()
