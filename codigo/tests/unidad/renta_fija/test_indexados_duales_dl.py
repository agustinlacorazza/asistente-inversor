"""Pruebas unitarias de instrumentos CER, TAMAR/BADLAR, duales y dollar-linked (`v4` §4.1)."""

from __future__ import annotations

from datetime import date

import pytest
from inversor.dominio.renta_fija.dollar_linked import analizar_dollar_linked, flujos_dollar_linked
from inversor.dominio.renta_fija.duales import analizar_dual, flujos_dual
from inversor.dominio.renta_fija.indexados import (
    analizar_cer,
    analizar_tasa_variable,
    cer_rezago_10_habiles,
    flujos_cer,
)


def _serie_cer() -> list[tuple[date, float]]:
    # Serie diaria simplificada con crecimiento constante
    return [
        (date(2026, 1, 2), 100.0),
        (date(2026, 6, 1), 115.0),
        (date(2026, 11, 20), 130.0),
        (date(2026, 12, 1), 132.0),
        (date(2026, 12, 15), 134.0),
    ]


def test_cer_rezago_10_habiles_y_calculo_real() -> None:
    cer = _serie_cer()
    feriados = frozenset({"12-08"})
    val, supuesto = cer_rezago_10_habiles(date(2026, 12, 15), cer, feriados)
    assert val == pytest.approx(130.0)
    assert supuesto is False

    val_fut, supuesto_fut = cer_rezago_10_habiles(date(2027, 6, 15), cer, feriados)
    assert val_fut == pytest.approx(134.0)
    assert supuesto_fut is True

    definicion = {
        "cer_emision": 100.0,
        "flujos": [
            {"fecha": "2027-06-15", "interes_pct": 1.0, "amortizacion_pct": 50.0},
            {"fecha": "2027-12-15", "interes_pct": 0.5, "amortizacion_pct": 50.0},
        ],
    }
    fl, aviso = flujos_cer(definicion, cer, feriados)
    assert len(fl) == 2
    assert aviso == "supuesto: índice constante"
    assert fl[0]["monto_ars"] == pytest.approx(51.0 * 1.34, rel=1e-6)

    res = analizar_cer(
        "TX_SINT", definicion, precio_ars=125.0, liq=date(2026, 12, 15), cer_serie=cer, feriados=feriados
    )
    assert res["estado"] == "analizado"
    assert res["tir"] > 0
    assert res["duracion"] > 0
    assert res["paridad"] == pytest.approx(125.0 / 130.0, rel=1e-4)
    assert res["valor_tecnico"] == pytest.approx(130.0, rel=1e-4)


def test_tamar_promedio_mas_margen_y_aviso() -> None:
    tamar = [
        (date(2026, 9, 15), 32.0),
        (date(2026, 11, 15), 36.0),
        (date(2026, 12, 15), 34.0),
    ]
    definicion = {
        "tasa": {"tipo": "tamar", "margen": 2.0},
        "flujos": [
            {"fecha": "2026-09-15", "interes_pct": 0.0, "amortizacion_pct": 0.0},
            {"fecha": "2027-03-15", "interes_pct": 0.0, "amortizacion_pct": 100.0},
        ],
    }
    res = analizar_tasa_variable("TT_SINT", definicion, precio_ars=102.0, liq=date(2026, 12, 15), tasa_serie=tamar)
    assert res["aviso"] == "supuesto: índice constante"
    assert res["tir"] > 0
    assert res["flujos"][-1]["monto_ars"] > 100.0


def test_dual_elige_maximo_entre_fija_y_tamar() -> None:
    tamar = [(date(2026, 10, 1), 36.0), (date(2026, 12, 15), 36.0)]
    definicion = {
        "capitaliza": False,
        "tasa": {"tipo": "tamar", "margen": 0.0},
        "flujos": [
            {"fecha": "2026-09-15", "interes_pct": 0.0, "amortizacion_pct": 0.0},
            {"fecha": "2027-03-15", "interes_pct": 10.0, "amortizacion_pct": 50.0},
            {"fecha": "2027-09-15", "interes_pct": 30.0, "amortizacion_pct": 50.0},
        ],
    }
    fl, _ = flujos_dual(definicion, tamar)
    # 2027-03-15 (~181d): Tamar ~36% TNA (~17.8%) > fija 10%;
    # 2027-09-15 sobre residual 50: fija 30% > Tamar (~9%)
    assert fl[0]["tasa_aplicada"] == "tamar"
    assert fl[1]["tasa_aplicada"] == "fija"

    res = analizar_dual("DUAL_SINT", definicion, precio_ars=105.0, liq=date(2026, 12, 15), tasa_serie=tamar)
    assert res["tir"] > 0
    assert res["duracion"] > 0


def test_dollar_linked_ajusta_por_a3500_y_calcula_tir_usd() -> None:
    fx = [(date(2026, 1, 10), 1000.0), (date(2026, 12, 15), 1200.0)]
    definicion = {
        "fx_emision": 1000.0,
        "flujos": [
            {"fecha": "2027-06-15", "interes_pct": 2.0, "amortizacion_pct": 100.0},
        ],
    }
    fl, aviso = flujos_dollar_linked(definicion, fx)
    assert fl[0]["monto_ars"] == pytest.approx(102.0 * 1200.0)
    assert aviso == "supuesto: índice constante"

    res = analizar_dollar_linked("DL_SINT", definicion, precio_ars=120000.0, liq=date(2026, 12, 15), fx_serie=fx)
    assert res["tir"] > 0
    assert res["paridad"] == pytest.approx(1.0, rel=1e-4)
