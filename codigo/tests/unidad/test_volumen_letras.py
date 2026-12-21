"""G10: el volumen de las letras sale de las fotos de data912 cuando ArgentinaDatos no lo trae.

El formato nuevo de /finanzas/letras no incluye `volumenEfectivoArs`: sin este respaldo todas las letras quedaban
con volumen 0, ninguna pasaba el mínimo y la clase «pesos» salía vacía aunque las letras y sus precios estuvieran
en la base.
"""

from __future__ import annotations

from datetime import date

import pytest
from inversor.dominio.planes.mercado import Dia

HOY = date(2026, 12, 17)
MINIMO = 1_000_000_000


def _letra(ticker, dias, volumen=0, precio=103.0, tem=0.02):
    return {
        "ticker": ticker,
        "vence": "2027-02-26",
        "dias": dias,
        "tem": tem,
        "tea": 0.28,
        "tna": 0.25,
        "volumen": volumen,
        "precio": precio,
    }


def _dia(letras, fotos):
    d = Dia.__new__(Dia)
    d.hoy = HOY
    d.perfil = {"pesos": {"volumen_minimo_ars": MINIMO}}
    d.pesos = {"letras": letras}
    d.inflacion_mensual = 0.0177
    d.tna_caucion = None
    d.costos = {"pesos": 0.012}
    d.cfg = {}
    d._ultimas_fotos = lambda panel, n: fotos.get(panel, [])[:n]
    return d


def _elegida(dia, meses):
    dentro, faltan = {}, {}
    dia._letra(dentro, faltan, meses)
    return dentro, faltan


def test_sin_volumen_en_la_letra_se_usa_el_de_las_fotos_de_data912():
    fotos = {"arg_notes": [{"S26F7": {"c": 103.37, "v": 13_573_718_333.0}}]}
    dentro, faltan = _elegida(_dia([_letra("S26F7", 70)], fotos), 3)
    assert faltan == {}
    assert dentro["pesos"][0]["ticker"] == "S26F7"
    assert dentro["pesos"][0]["volumen_ars"] == pytest.approx(13_573_718_333.0 * 103.37 / 100)


def test_busca_la_letra_tambien_en_el_panel_de_bonos():
    fotos = {"arg_notes": [{}], "arg_bonds": [{"T15E7": {"c": 158.2, "v": 28_937_608_766.0}}]}
    dentro, faltan = _elegida(_dia([_letra("T15E7", 28, precio=158.2)], fotos), 3)
    assert faltan == {} and dentro["pesos"][0]["ticker"] == "T15E7"


def test_promedia_las_ultimas_fotos_y_no_depende_de_un_dia_sin_operaciones():
    fotos = {
        "arg_notes": [
            {"S26F7": {"c": 103.0, "v": 0}},  # feriado o sin operaciones
            {"S26F7": {"c": 103.0, "v": 20e9}},
            {"S26F7": {"c": 103.0, "v": 10e9}},
        ]
    }
    dentro, _ = _elegida(_dia([_letra("S26F7", 70)], fotos), 3)
    assert dentro["pesos"][0]["volumen_ars"] == pytest.approx(15e9 * 1.03)


def test_si_el_volumen_real_es_bajo_la_letra_sigue_sin_pasar_el_minimo():
    fotos = {"arg_notes": [{"S26F7": {"c": 103.0, "v": 1_000_000.0}}]}
    dentro, faltan = _elegida(_dia([_letra("S26F7", 70)], fotos), 3)
    assert dentro == {} and "pesos" in faltan


def test_sin_datos_de_volumen_en_ningun_lado_no_se_inventa_uno():
    dentro, faltan = _elegida(_dia([_letra("S26F7", 70)], {}), 3)
    assert dentro == {} and "pesos" in faltan


def test_el_volumen_propio_de_la_letra_manda_si_viene():
    fotos = {"arg_notes": [{"S26F7": {"c": 103.0, "v": 1.0}}]}
    dentro, faltan = _elegida(_dia([_letra("S26F7", 70, volumen=5e10)], fotos), 3)
    assert faltan == {} and dentro["pesos"][0]["volumen_ars"] == 5e10
