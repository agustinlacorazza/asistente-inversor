"""G9: ningún plan se recomienda si espera perderle a la inflación o rendir menos que lo más seguro.

Premisa del sistema: buscar el mayor retorno real. Una regla de riesgo (`p_max`) no puede empujar a un reparto que
rinde menos que quedarse quieto en lo más seguro. Si ningún reparto dentro del riesgo aceptado pasa el piso, el
plan dice que no hay inversión que valga la pena hoy.
"""

from __future__ import annotations

import copy

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import planes as app_planes
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.carga import planes_config
from inversor.dominio.planes import armado as planes_armado
from inversor.dominio.planes import calculo
from inversor.dominio.planes import planificador as pl

from tests import base_de_prueba

W1, W2, W3 = (10,) * 10, (20,) + (10,) * 8 + (0,), (30,) + (10,) * 7 + (0, 0)
CURVA = [(W1, 0.01, 0.02), (W2, 0.02, 0.04), (W3, 0.03, 0.06)]
PROBS = {W1: 0.30, W2: 0.40, W3: 0.50}


class TestElegirConPiso:
    def test_sin_piso_elige_como_siempre(self):
        assert pl.elegir(CURVA, 0.07, 0.0)[0] == W3

    def test_descarta_los_que_rinden_menos_que_el_piso(self):
        assert pl.elegir(CURVA, 0.07, 0.05, piso=0.015)[0] == W2  # la robustez no puede bajar del piso

    def test_si_ninguno_llega_al_piso_no_hay_plan(self):
        assert pl.elegir(CURVA, 0.07, 0.0, piso=0.05) is None

    def test_p_max_no_puede_empujar_por_debajo_del_piso(self):
        # Sin piso, p_max 0,35 elegiría W1 (rinde 1 %). Con piso de 1,5 %, W1 no cuenta y ninguno que sí cuenta llega:
        # se elige el que menos puede perder de los que pasan el piso (G29).
        assert pl.elegir(CURVA, 0.07, 0.0, 0.35, PROBS)[0] == W1
        assert pl.elegir(CURVA, 0.07, 0.0, 0.35, PROBS, 0.015)[0] == W2

    def test_p_max_sigue_valiendo_entre_los_que_pasan_el_piso(self):
        assert pl.elegir(CURVA, 0.07, 0.0, 0.45, PROBS, 0.015)[0] == W2

    def test_el_piso_cero_descarta_a_los_que_pierden_contra_la_inflacion(self):
        curva = [(W1, -0.004, 0.02), (W2, 0.02, 0.04)]
        assert pl.elegir(curva, 0.03, 0.0, piso=0.0) is None  # el único que entra en el tope pierde


def _generar(cfg):
    base = base_de_prueba.crear()
    try:
        perfil = cargar_perfil()
        return planes_armado.generar(app_planes._dia(RepositorioSQLite(base), perfil, cfg), perfil, cfg)
    finally:
        base.close()


@pytest.fixture(scope="module")
def resultado():
    return _generar(planes_config())


class TestEnElPaquete:
    def test_los_topes_publican_el_piso_y_nunca_es_negativo(self, resultado):
        topes = resultado["paquete"]["topes"]
        vistos = 0
        for perfil in ("moderado", "alto"):
            for h, t in topes[perfil].items():
                assert t["piso"] >= 0, (perfil, h)
                vistos += 1
        assert vistos

    def test_el_piso_no_es_menor_que_lo_que_rinde_la_liquidez(self, resultado):
        pq = resultado["paquete"]
        k = [c["clave"] for c in pq["clases"]].index("liquidez")
        for perfil in ("moderado", "alto"):
            for h, t in pq["topes"][perfil].items():
                assert t["piso"] >= pq["esperado_real"][h][k] - 1e-9, (perfil, h)

    def test_ningun_plan_recomendado_rinde_menos_que_el_piso(self, resultado):
        pq = resultado["paquete"]
        vistos = 0
        for plan in resultado["planes"]:
            if plan["estado"] == "sin_plan":
                continue
            piso = pq["topes"][plan["perfil"]][str(plan["horizonte"])]["piso"]
            assert plan["real"]["esperado"] >= piso - 1e-6, (plan["perfil"], plan["horizonte"])
            vistos += 1
        assert vistos

    def test_si_nada_pasa_el_piso_el_plan_lo_dice_y_no_recomienda(self, resultado):
        pq = copy.deepcopy(resultado["paquete"])
        pq["topes"]["moderado"]["6"]["piso"] = 5.0  # 500 %: ningún reparto lo alcanza
        plan = calculo.calcular(pq, "moderado", 6, 1_000_000)
        assert plan["estado"] == "sin_plan"
        assert "inflación" in plan["motivo"]
        assert plan["clases"] == {}

    def test_un_ajuste_a_mano_por_debajo_del_piso_avisa_pero_no_se_bloquea(self, resultado):
        pq = copy.deepcopy(resultado["paquete"])
        pq["topes"]["moderado"]["6"]["piso"] = 5.0
        plan = calculo.calcular(pq, "moderado", 6, 1_000_000, manual={"liquidez": 100})
        assert plan["estado"] != "sin_plan"
        assert any("inflación" in a for a in plan["avisos"])
