"""G29: el costo de comprar y vender se reparte en el plazo de tenencia, no entero en 3 o 6 meses.

Solo cambia lo que se **espera ganar**. El costo de la operación que se muestra sigue siendo el completo, y la letra
que se tiene hasta el vencimiento paga su compra entera (cada letra nueva se compra de nuevo).
"""

from __future__ import annotations

import copy
from datetime import date
from types import SimpleNamespace

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import planes as app_planes
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.carga import planes_config
from inversor.dominio.planes import armado as planes_armado
from inversor.dominio.planes.escenarios_plan import costo_del_plazo, factor_tenencia

from tests import base_de_prueba


def _generar(tenencia):
    cfg = copy.deepcopy(planes_config())
    cfg["tenencia_costo_meses"] = tenencia
    base = base_de_prueba.crear()
    try:
        perfil = cargar_perfil()
        return planes_armado.generar(app_planes._dia(RepositorioSQLite(base), perfil, cfg), perfil, cfg)["paquete"]
    finally:
        base.close()


@pytest.fixture(scope="module")
def entero():
    return _generar(None)


@pytest.fixture(scope="module")
def repartido():
    return _generar(24)


def test_la_configuracion_reparte_en_24_meses():
    assert planes_config()["tenencia_costo_meses"] == 24


@pytest.mark.parametrize(
    ("tenencia", "meses", "esperado"), [(None, 3, 1.0), (24, 3, 0.125), (24, 6, 0.25), (24, 12, 0.5), (3, 6, 1.0)]
)
def test_parte_del_costo_que_carga_un_plazo(tenencia, meses, esperado):
    assert factor_tenencia({"tenencia_costo_meses": tenencia}, meses) == pytest.approx(esperado)


@pytest.mark.parametrize(
    ("tenencia", "clase", "dias", "esperado"),
    [
        (24, "pesos", 60, 0.006),  # vence antes del plazo: su compra entera
        (24, "pesos", 180, 0.003),  # vence después: se tiene hasta el vencimiento, la compra repartida hasta ahí
        (24, "mercado_amplio", 0, 0.0015),  # no vence: ida y vuelta repartido en 24 meses
        (None, "pesos", 180, 0.012),  # sin reparto: como antes, se vende al terminar el plazo
    ],
)
def test_costo_de_cada_instrumento_a_3_meses(tenencia, clase, dias, esperado):
    dia = SimpleNamespace(
        hoy=date(2026, 12, 21),  # a 3 meses son 90 días
        costos={"pesos": 0.012, "cedear": 0.012},
        cfg={"tenencia_costo_meses": tenencia},
    )
    assert costo_del_plazo(dia, clase, {"dias": dias}, 3) == pytest.approx(esperado)


@pytest.mark.parametrize("h", ["3", "6"])
def test_el_esperado_de_una_accion_carga_solo_la_parte_del_plazo(entero, repartido, h):
    completo = entero["expectativas"][h]["SPY"]["componentes"]["costo"]
    parte = repartido["expectativas"][h]["SPY"]["componentes"]["costo"]
    assert completo < 0
    assert parte == pytest.approx(completo * int(h) / 24)


def test_el_texto_dice_que_el_costo_esta_repartido(repartido):
    assert "repartido en 24 meses" in repartido["expectativas"]["6"]["SPY"]["texto"]


def test_la_letra_hasta_el_vencimiento_paga_su_compra_entera(entero, repartido):
    assert repartido["r_pesos"]["6"]["S0001"] == pytest.approx(entero["r_pesos"]["6"]["S0001"])
    letras = [c["clave"] for c in repartido["clases"]].index("pesos")
    assert repartido["esperado_real"]["6"][letras] == pytest.approx(entero["esperado_real"]["6"][letras])


def test_el_costo_de_operar_que_se_muestra_sigue_completo(entero, repartido):
    for ticker, info in entero["instrumentos"].items():
        assert repartido["instrumentos"][ticker]["costo"] == pytest.approx(info["costo"]), ticker


def test_el_paquete_dice_en_cuantos_meses_se_repartio(repartido, entero):
    assert repartido["tenencia_costo_meses"] == 24
    assert entero["tenencia_costo_meses"] is None
