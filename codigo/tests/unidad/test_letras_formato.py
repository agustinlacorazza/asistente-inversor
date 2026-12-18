"""ArgentinaDatos cambió /finanzas/letras de una lista a un objeto con la lista adentro."""

from __future__ import annotations

import pytest
from inversor.adaptadores.fuentes import argentinadatos
from inversor.adaptadores.fuentes.argentinadatos import _validar_letras
from inversor.dominio.pesos.calculos import pesos_desde_datos
from pydantic import ValidationError

OBJETO = {
    "fechaActualizacion": "2026-12-18T01:39:57.319Z",
    "letras": [
        {
            "ticker": "T15E7",
            "precioArs": 158.2,
            "tnaPorcentaje": 23.93,
            "teaPorcentaje": 26.76,
            "temPorcentaje": 2,
            "fechaVencimiento": "2027-01-15",
        }
    ],
}


def test_acepta_el_objeto_actual():
    assert _validar_letras(OBJETO).letras[0].ticker == "T15E7"


def test_acepta_la_lista_vieja():
    assert _validar_letras([{"simbolo": "S30J6", "precio": 105.2}])[0].simbolo == "S30J6"


def test_rechaza_una_letra_sin_nombre():
    with pytest.raises(ValidationError):
        _validar_letras({"letras": [{"precioArs": 1.0}]})


def test_letras_devuelve_el_objeto_que_espera_pesos_desde_datos(monkeypatch):
    monkeypatch.setattr(argentinadatos, "pedir", lambda *a, **k: OBJETO)
    foto = argentinadatos.letras()
    assert foto["fechaActualizacion"].startswith("2026-12-18")
    from datetime import date

    pesos = pesos_desde_datos(
        date(2026, 12, 18), foto, {}, {}, [(date(2026, 12, 18), 1744.65)], None, None, [], None, []
    )
    assert [x["ticker"] for x in pesos["letras"]] == ["T15E7"]


def test_lista_vieja_se_envuelve_en_objeto(monkeypatch):
    monkeypatch.setattr(argentinadatos, "pedir", lambda *a, **k: [{"simbolo": "X"}])
    assert argentinadatos.letras() == {"fechaActualizacion": None, "letras": [{"simbolo": "X"}]}


def test_desde_incremental_nunca_es_futuro():
    from datetime import date

    from inversor.adaptadores.fuentes.ingesta import desde_incremental

    hoy, largo = date(2026, 12, 18), date(2013, 12, 1)
    assert desde_incremental(None, hoy, largo) == largo
    assert desde_incremental(date(2026, 12, 16), hoy, largo) == date(2026, 12, 6)
    assert desde_incremental(date(2027, 1, 29), hoy, largo) == date(2026, 12, 8)
