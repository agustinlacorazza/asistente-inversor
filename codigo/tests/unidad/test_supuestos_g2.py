"""G2: el dólar a corto plazo no se devalúa más que la inflación esperada (más un margen) y los cupones se reinvierten."""

from __future__ import annotations

import pytest
from inversor.dominio.proyecciones.expectativas import ccl_escenarios

PERFIL = {"acompaña_inflacion": 60, "va_al_techo_de_banda": 30, "salto_cambiario": 10}
INFLACION_MENSUAL = 0.0178  # ~23,5 % anual (REM)
TECHO = 0.1675  # banda a 3 meses sobre el CCL del 17/12/2026
SALTO = 0.30


def _suba_esperada(meses):
    esc = ccl_escenarios(PERFIL, meses, INFLACION_MENSUAL, TECHO, SALTO)
    assert sum(q for _, q, _ in esc) == pytest.approx(1.0)
    return sum(q * d for _, q, d in esc)


def test_a_tres_meses_la_suba_esperada_queda_cerca_de_la_inflacion():
    inflacion = (1 + INFLACION_MENSUAL) ** 3 - 1
    assert _suba_esperada(3) <= inflacion + 0.02
    assert _suba_esperada(3) >= inflacion


def test_la_suba_esperada_crece_con_el_plazo():
    valores = [_suba_esperada(h) for h in (3, 6, 12)]
    assert valores == sorted(valores)


def test_a_doce_meses_conserva_el_reparto_del_perfil():
    esc = {n: q for n, q, _ in ccl_escenarios(PERFIL, 12, INFLACION_MENSUAL, TECHO, SALTO)}
    assert esc == pytest.approx({"acompaña_inflacion": 0.6, "va_al_techo_de_banda": 0.3, "salto_cambiario": 0.1})


def test_reinvertir_cupones_rinde_mas_que_dejarlos_quietos():
    from datetime import date

    from inversor.config.carga import config
    from inversor.dominio.renta_fija.rendimiento import hpr

    datos, liq = config("bonos"), date(2026, 12, 18)
    quieto = hpr("AL30", 52.0, 0.136, liq, 12, datos)
    reinvertido = hpr("AL30", 52.0, 0.136, liq, 12, datos, reinvertir_a=0.136)
    assert reinvertido > quieto
    assert reinvertido - quieto < 0.05
