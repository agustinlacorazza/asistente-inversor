"""B1 y B3 de G16: un solo «más probable» y orden fijo base → favorable → adverso."""

from __future__ import annotations

from inversor.dominio.observatorio.tesis import validar_estructura_tesis


def _esc(nombre, verosimilitud):
    return {"nombre": nombre, "verosimilitud": verosimilitud, "narrativa": "n", "disparadores": [], "implicancias": []}


def _tesis(escenarios):
    return {
        "panorama": {"nacional": "n", "internacional": "i"},
        "ejes": [],
        "escenarios": escenarios,
        "senales": [],
    }


def test_solo_el_base_queda_como_mas_probable():
    tesis, descartes = validar_estructura_tesis(
        _tesis([_esc("favorable", "mas_probable"), _esc("adverso", "posible"), _esc("base", "mas_probable")]),
        series_disponibles=set(),
    )
    por_nombre = {e["nombre"]: e["verosimilitud"] for e in tesis["escenarios"]}
    assert por_nombre == {"base": "mas_probable", "favorable": "posible", "adverso": "posible"}
    assert "verosimilitud_corregida:favorable" in descartes


def test_no_se_corrige_lo_que_ya_esta_bien():
    tesis, descartes = validar_estructura_tesis(
        _tesis([_esc("base", "mas_probable"), _esc("favorable", "posible"), _esc("adverso", "poco_probable")]),
        series_disponibles=set(),
    )
    assert descartes == []
    assert [e["verosimilitud"] for e in tesis["escenarios"]] == ["mas_probable", "posible", "poco_probable"]


def test_los_escenarios_salen_siempre_en_el_mismo_orden():
    tesis, _ = validar_estructura_tesis(
        _tesis([_esc("favorable", "posible"), _esc("adverso", "poco_probable"), _esc("base", "mas_probable")]),
        series_disponibles=set(),
    )
    assert [e["nombre"] for e in tesis["escenarios"]] == ["base", "favorable", "adverso"]
