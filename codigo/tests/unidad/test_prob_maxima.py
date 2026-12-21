"""G8: la chance máxima de perderle a la inflación (`p_max`) entra en la elección del reparto.

Regla (conservadora): entre los repartos que caben en el tope de pérdida, se prefieren los que no pasan `p_max`. Si
ninguno lo logra, se elige el que menos puede perder (entre los que pasan el piso) y el plan lo dice: nunca se deja
sin plan por esto (G29, decisión de la persona del 21/12/2026).
"""

from __future__ import annotations

import copy

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import planes as app_planes
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.carga import planes_config
from inversor.dominio.planes import armado as planes_armado
from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import elegir_reparto
from inversor.dominio.planes.planificador import SUMAS
from inversor.dominio.riesgo.escenarios import CLASES

from tests import base_de_prueba

W1, W2, W3 = (10,) * 10, (20,) + (10,) * 8 + (0,), (30,) + (10,) * 7 + (0, 0)
CURVA = [(W1, 0.01, 0.02), (W2, 0.02, 0.04), (W3, 0.03, 0.06)]
PROBS = {W1: 0.30, W2: 0.40, W3: 0.50}


class TestElegirConProbabilidad:
    def test_sin_p_max_elige_como_siempre(self):
        assert pl.elegir(CURVA, 0.07, 0.0)[0] == W3

    @pytest.mark.parametrize(("p_max", "esperado"), [(0.35, W1), (0.45, W2), (0.55, W3)])
    def test_prefiere_el_de_mayor_rendimiento_que_no_pasa_p_max(self, p_max, esperado):
        assert pl.elegir(CURVA, 0.07, 0.0, p_max, PROBS)[0] == esperado

    def test_si_ninguno_llega_a_p_max_elige_el_mas_prudente(self):
        # G29: antes ignoraba la regla y elegía el de mayor rendimiento, y «Moderado» salía más riesgoso que «Alto».
        assert pl.elegir(CURVA, 0.07, 0.0, 0.10, PROBS)[0] == W1

    def test_el_mas_prudente_tambien_respeta_el_piso(self):
        assert pl.elegir(CURVA, 0.07, 0.0, 0.10, PROBS, 0.015)[0] == W2

    def test_el_tope_de_riesgo_manda_sobre_p_max(self):
        # W1 es el único que cumple p_max pero tiene que caber en el tope: si no cabe, nadie cabe.
        assert pl.elegir(CURVA, 0.01, 0.0, 0.35, PROBS) is None

    def test_sin_probabilidades_el_p_max_no_hace_nada(self):
        assert pl.elegir(CURVA, 0.07, 0.0, 0.35, None)[0] == W3

    def test_la_robustez_se_aplica_dentro_de_los_que_cumplen(self):
        # Con robustez grande gana el de menor riesgo entre los que cumplen p_max.
        assert pl.elegir(CURVA, 0.07, 0.05, 0.45, PROBS)[0] == W1


def _paquete(punto_alto, tope_alto=0.10):
    """Dos perfiles con un solo plazo: «Moderado» tiene un único reparto, que no llega a su chance máxima."""
    w_mod, w_alto = [0, 20, 20, 20, 0, 0, 20, 0, 0, 20], [20, 20, 0, 0, 0, 0, 20, 20, 0, 20]
    limites = {"max_clase": dict.fromkeys(CLASES, 100), **{clave: 100 for clave, _, _ in SUMAS}, "liquidez_minima": 0}

    def punto(w, esperado, cvar, prob):
        return {"w": w, "esperado": esperado, "cvar": cvar, "prob": prob}

    alto = punto(w_alto, *punto_alto)
    return (
        {
            "robustez": 0.0,
            "topes": {
                "moderado": {"3": {"defecto": 0.05, "prob_max": 0.30, "piso": 0.0}},
                "alto": {"3": {"defecto": tope_alto, "prob_max": 0.40, "piso": 0.0}},
            },
            "limites": {"moderado": {"3": limites}, "alto": {"3": limites}},
            "frontera": {"moderado": {"3": [punto(w_mod, 0.01, 0.020, 0.50)]}, "alto": {"3": [alto]}},
        },
        w_mod,
        w_alto,
    )


class TestModeradoNuncaMasRiesgosoQueAlto:
    """G29: los límites más anchos de «Alto» dejan armar un reparto apenas más prudente que el de «Moderado»."""

    def test_alto_toma_el_de_moderado_si_el_suyo_es_mas_cauto_y_tampoco_llega(self):
        paquete, w_mod, _ = _paquete((0.01, 0.018, 0.50))
        assert elegir_reparto(paquete, "moderado", "3", 0.05)[0] == w_mod
        assert elegir_reparto(paquete, "alto", "3", 0.10)[0] == w_mod

    def test_si_el_de_alto_llega_a_su_chance_y_el_otro_no_se_queda_con_el_suyo(self):
        paquete, _, w_alto = _paquete((0.01, 0.018, 0.35))
        assert elegir_reparto(paquete, "alto", "3", 0.10)[0] == w_alto

    def test_si_el_de_alto_rinde_mas_que_el_de_moderado_no_se_cambia_por_uno_peor(self):
        paquete, _, w_alto = _paquete((0.02, 0.018, 0.50))
        assert elegir_reparto(paquete, "alto", "3", 0.10)[0] == w_alto

    def test_no_pasa_por_encima_del_riesgo_que_la_persona_acepto(self):
        paquete, _, w_alto = _paquete((0.01, 0.018, 0.50))
        assert elegir_reparto(paquete, "alto", "3", 0.019)[0] == w_alto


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
    def test_la_configuracion_trae_el_maximo_de_cada_perfil_y_plazo(self):
        cfg = planes_config()
        assert cfg["perfiles"]["moderado"]["prob_perder_max_pct"] == {"3": 35, "6": 30, "12": 25}
        assert cfg["perfiles"]["alto"]["prob_perder_max_pct"] == {"3": 45, "6": 40, "12": 35}

    def test_cada_punto_de_la_frontera_trae_su_chance_de_perderle_a_la_inflacion(self, resultado):
        pq = resultado["paquete"]
        vistos = 0
        for perfil in ("moderado", "alto"):
            for h, puntos in pq["frontera"][perfil].items():
                esc = pq["escenarios_real"].get(h) or pq["escenarios"][h]
                for punto in puntos:
                    w = [x / 100 for x in punto["w"]]
                    directa = sum(
                        p
                        for p, fila in zip(esc["p"], esc["R"], strict=True)
                        if sum(a * b for a, b in zip(w, fila, strict=True)) < 0
                    )
                    assert punto["prob"] == pytest.approx(directa, abs=1e-6), (perfil, h)
                    vistos += 1
        assert vistos

    def test_los_topes_publican_el_maximo(self, resultado):
        topes = resultado["paquete"]["topes"]
        assert topes["moderado"]["3"]["prob_max"] == pytest.approx(0.35)
        assert topes["alto"]["6"]["prob_max"] == pytest.approx(0.40)

    def test_el_plan_cumple_p_max_si_algun_reparto_admisible_lo_cumple_y_si_no_lo_avisa(self, resultado):
        pq = resultado["paquete"]
        for plan in resultado["planes"]:
            if plan["estado"] == "sin_plan":
                continue
            h = str(plan["horizonte"])
            tope = pq["topes"][plan["perfil"]][h]
            admisibles = [
                p for p in pq["frontera"][plan["perfil"]][h] if p["cvar"] <= tope["defecto"] + 1e-9 and "prob" in p
            ]
            hay = any(p["prob"] <= tope["prob_max"] + 1e-9 for p in admisibles)
            avisos = " ".join(plan["avisos"])
            if hay:
                assert plan["real"]["prob_perder"] <= tope["prob_max"] + 1e-6, (plan["perfil"], h)
                assert "máximo de tu perfil" not in avisos
            elif plan["real"]["prob_perder"] > tope["prob_max"]:
                assert "máximo de tu perfil" in avisos, (plan["perfil"], h)

    def test_sin_maximo_en_la_configuracion_todo_sigue_igual(self):
        cfg = copy.deepcopy(planes_config())
        for p in cfg["perfiles"].values():
            p["prob_perder_max_pct"] = {}
        sin = _generar(cfg)
        assert all(
            "prob_max" not in t or t["prob_max"] is None
            for plazos in sin["paquete"]["topes"].values()
            for t in plazos.values()
        )
        assert all("máximo de tu perfil" not in " ".join(p["avisos"]) for p in sin["planes"])
