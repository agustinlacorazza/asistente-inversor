"""Pruebas de los controles estructurales deterministas de la tesis (`15/03` §10)."""

from __future__ import annotations

from inversor.dominio.observatorio.tesis import validar_estructura_tesis


def _escenario(nombre, verosimilitud="posible", implicancias=()):
    return {
        "nombre": nombre,
        "verosimilitud": verosimilitud,
        "narrativa": "narrativa",
        "disparadores": [],
        "implicancias": list(implicancias),
    }


def _tesis_base(**extra):
    base = {
        "panorama": {"nacional": "n", "internacional": "i"},
        "ejes": [{"eje": "AR-MON"}, {"eje": "AR-INF"}, {"eje": "AR-DEU"}],
        "escenarios": [
            _escenario("base", "mas_probable"),
            _escenario("favorable", "posible"),
            _escenario("adverso", "poco_probable"),
        ],
        "senales": [{"serie": "ar.riesgo", "escenario": "base"}],
        "cambios_vs_anterior": [],
        "incertidumbres": [],
        "autocritica": "",
    }
    base.update(extra)
    return base


def test_tesis_valida_pasa_sin_descartes():
    tesis, descartes = validar_estructura_tesis(_tesis_base(), series_disponibles={"ar.riesgo"})
    assert descartes == []
    assert len(tesis["ejes"]) == 3
    assert len(tesis["senales"]) == 1


def test_escenarios_de_mas_o_de_menos_se_rechazan():
    tesis = _tesis_base(escenarios=[_escenario("base", "mas_probable"), _escenario("favorable")])
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles=set())
    assert salida is None
    assert "escenarios_invalidos" in descartes


def test_base_que_no_es_mas_probable_se_rechaza():
    tesis = _tesis_base(
        escenarios=[
            _escenario("base", "posible"),
            _escenario("favorable", "mas_probable"),
            _escenario("adverso", "poco_probable"),
        ]
    )
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles=set())
    assert salida is None
    assert "escenarios_invalidos" in descartes


def test_nombres_de_escenario_repetidos_se_rechazan():
    tesis = _tesis_base(
        escenarios=[
            _escenario("base", "mas_probable"),
            _escenario("base", "posible"),
            _escenario("adverso", "poco_probable"),
        ]
    )
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles=set())
    assert salida is None
    assert "escenarios_invalidos" in descartes


def test_implicancia_de_clase_inexistente_se_descarta():
    tesis = _tesis_base(
        escenarios=[
            _escenario("base", "mas_probable", implicancias=[{"clase": "clase_inventada", "efecto": "favorece"}]),
            _escenario("favorable", "posible"),
            _escenario("adverso", "poco_probable"),
        ]
    )
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles=set())
    assert salida is not None
    base_esc = next(e for e in salida["escenarios"] if e["nombre"] == "base")
    assert base_esc["implicancias"] == []
    assert any("implicancia_descartada" in d for d in descartes)


def test_implicancia_de_clase_repetida_en_el_mismo_escenario_se_descarta():
    tesis = _tesis_base(
        escenarios=[
            _escenario(
                "base",
                "mas_probable",
                implicancias=[
                    {"clase": "bonos_usd", "efecto": "favorece"},
                    {"clase": "bonos_usd", "efecto": "perjudica"},
                ],
            ),
            _escenario("favorable", "posible"),
            _escenario("adverso", "poco_probable"),
        ]
    )
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles=set())
    base_esc = next(e for e in salida["escenarios"] if e["nombre"] == "base")
    assert len(base_esc["implicancias"]) == 1
    assert any("implicancia_descartada" in d for d in descartes)


def test_senal_de_serie_inexistente_se_descarta_con_motivo():
    tesis = _tesis_base(senales=[{"serie": "ar.serie_inventada", "escenario": "base"}])
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles={"ar.riesgo"})
    assert salida["senales"] == []
    assert "senal_descartada:ar.serie_inventada:serie_no_evaluable" in descartes


def test_senal_con_escenario_inexistente_se_descarta():
    tesis = _tesis_base(senales=[{"serie": "ar.riesgo", "escenario": "catastrofico"}])
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles={"ar.riesgo"})
    assert salida["senales"] == []
    assert any(d.startswith("senal_descartada:ar.riesgo") for d in descartes)


def test_eje_repetido_se_descarta_quedando_solo_el_primero():
    tesis = _tesis_base(ejes=[{"eje": "AR-MON"}, {"eje": "AR-MON"}, {"eje": "AR-INF"}])
    salida, descartes = validar_estructura_tesis(tesis, series_disponibles=set())
    assert [e["eje"] for e in salida["ejes"]] == ["AR-MON", "AR-INF"]
    assert "eje_descartado:AR-MON" in descartes
