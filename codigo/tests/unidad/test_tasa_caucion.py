"""La caución de BYMA llega en % (22.0) o como fracción (0.22); el cálculo tiene que dar 22 % en los dos casos."""

from __future__ import annotations

from datetime import date

import pytest
from inversor.dominio.pesos.calculos import pesos_desde_datos


def _caucion_en(foto: list[list[float]]) -> list[float]:
    salida = pesos_desde_datos(date(2026, 12, 17), {}, {}, {}, [], [], [], foto, "2026-12-17", [])
    return [c["tna"] for c in salida["caucion"]]


@pytest.mark.parametrize(
    "foto",
    [
        [[1, 22.0], [7, 23.0], [30, 25.0]],  # en porcentaje
        [[1, 0.22], [7, 0.23], [30, 0.25]],  # como fracción (formato que devolvió BYMA el 17/12/2026)
    ],
)
def test_tna_de_caucion_queda_como_fraccion(foto: list[list[float]]) -> None:
    assert _caucion_en(foto) == pytest.approx([0.22, 0.23, 0.25])


def test_tasas_altas_en_porcentaje_no_se_confunden_con_fracciones() -> None:
    # 2023: caución por encima de 100 % anual.
    assert _caucion_en([[1, 110.0], [7, 118.0]]) == pytest.approx([1.10, 1.18])
