"""G18: derivados del cuaderno con fórmula escrita y casos hechos a mano."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from inversor.dominio.estudio import derivados as d

HOY = date(2026, 12, 18)


def test_tasa_real_ex_ante_usa_tea_contra_la_expectativa():
    # TNA 30 % mensualizada: TEA = (1+0,30/12)^12 - 1 = 34,49 %; REM 24 %: (1,3449/1,24) - 1 = 8,5 %
    assert d.tasa_real_ex_ante(30.0, 24.0) == pytest.approx(8.50, abs=0.05)
    assert d.tasa_real_ex_ante(None, 24.0) is None and d.tasa_real_ex_ante(30.0, None) is None


def test_tasa_real_ex_post_mensual():
    assert d.tasa_real_ex_post(24.0, 2.5) == pytest.approx(((1 + 0.24 / 12) / 1.025 - 1) * 100)
    assert d.tasa_real_ex_post(24.0, None) is None


def test_brecha_cambiaria():
    assert d.brecha_pct(1500.0, 1400.0) == pytest.approx(7.142857, abs=1e-4)
    assert d.brecha_pct(1500.0, 0.0) is None and d.brecha_pct(None, 1400.0) is None


def test_carry_en_dolares_resta_la_devaluacion_implicita():
    # tasa mensual 2 % y el dólar sube 1 % en el mes: carry = 1,02 / 1,01 - 1 = 0,99 %
    assert d.carry_usd_pct(24.0, 1010.0, 1000.0) == pytest.approx(((1 + 0.24 / 12) / 1.01 - 1) * 100)
    assert d.carry_usd_pct(24.0, None, 1000.0) is None


def test_breakeven_de_inflacion_empareja_vencimientos_cercanos():
    letras = [(date(2027, 3, 1), 30.0)]  # TEA nominal 30 %
    cer = [(date(2027, 3, 20), 5.0), (date(2028, 1, 1), 6.0)]  # TIR real
    be = d.breakeven_pct(letras, cer)
    assert be == pytest.approx(((1.30 / 1.05) - 1) * 100, abs=1e-6)


def test_breakeven_sin_par_cercano_es_sin_dato():
    assert d.breakeven_pct([(date(2027, 3, 1), 30.0)], [(date(2027, 9, 1), 5.0)]) is None
    assert d.breakeven_pct([], []) is None


def test_tipo_de_cambio_real_12m_necesita_las_cuatro_series():
    meses = [date(2025, 11, 1), date(2026, 11, 1)]
    ccl = [(meses[0], 1000.0), (meses[1], 1200.0)]
    cpi_us = [(meses[0], 300.0), (meses[1], 309.0)]
    ipc_ar = [(meses[0], 100.0), (meses[1], 130.0)]
    # (1200*309/130) / (1000*300/100) - 1 = 2852,3 / 3000 - 1 = -4,92 %
    assert d.tipo_de_cambio_real_12m_pct(ccl, cpi_us, ipc_ar) == pytest.approx(-4.9231, abs=1e-3)
    assert d.tipo_de_cambio_real_12m_pct(ccl, [], ipc_ar) is None


def test_riesgo_pais_contra_emergentes():
    assert d.riesgo_menos_emergentes(10.0, 3.0) == pytest.approx(13.0)  # sube riesgo y suben bonos emergentes
    assert d.riesgo_menos_emergentes(None, 3.0) is None


def test_terminos_de_intercambio_aproximados():
    assert d.terminos_intercambio_aprox(10.0, 5.0) == pytest.approx((1.10 / 1.05 - 1) * 100)
    assert d.terminos_intercambio_aprox(10.0, None) is None


def test_liquidez_de_letras_suma_solo_lo_declarado():
    letras = [{"volumen": 1.0e9}, {"volumen": None}, {"volumen": 2.0e9}, {}]
    assert d.liquidez_letras_ars(letras) == 3.0e9
    assert d.liquidez_letras_ars([]) is None


def test_ventana_de_fecha_comun():
    a = [(HOY, 1.0)]
    b = [(HOY - timedelta(days=2), 2.0)]
    assert d.valores_cercanos(a, b, dias=5) == (1.0, 2.0)
    assert d.valores_cercanos(a, [(HOY - timedelta(days=20), 2.0)], dias=5) is None
