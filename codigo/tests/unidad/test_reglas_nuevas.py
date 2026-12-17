"""Pruebas de reglas nuevas (`carry_pesos`, `valor_bonos`, `reparto_igual`) (`v4` §4.3)."""

from __future__ import annotations

from datetime import date, timedelta

from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.reglas.backtest import (
    carry_pesos,
    correr_desde_datos,
    reparto_igual,
    seleccionar_pesos_valor_bonos,
)


def _serie_sintetica(valor_ini: float, paso_diario: float, dias: int = 800) -> list[tuple[date, float]]:
    base = date(2024, 1, 2)
    return [(base + timedelta(days=i), round(valor_ini + i * paso_diario, 4)) for i in range(dias)]


def test_reparto_igual_y_carry_pesos_y_valor_bonos() -> None:
    base = {"SPY": 0.6, "VEA": 0.25, "GLD": 0.15}
    eq = reparto_igual({}, base)
    assert len(eq) == 3
    assert abs(sum(eq.values()) - 1.0) < 1e-9
    assert all(abs(v - 1.0 / 3.0) < 1e-9 for v in eq.values())

    params_cp = {"tasa_real_min_mensual_pct": 0.5, "max_suba_brecha_mensual_pct": 5.0, "ajuste_pp": 5.0}
    w_ok = carry_pesos(
        {}, base, contexto={"tasa_real_mensual_pct": 1.2, "suba_brecha_mensual_pct": 1.0}, params=params_cp
    )
    assert w_ok["GLD"] > base["GLD"]
    assert abs(sum(w_ok.values()) - 1.0) < 1e-9

    # Brecha salta > 5% -> mantiene asignación base
    w_no = carry_pesos(
        {}, base, contexto={"tasa_real_mensual_pct": 1.2, "suba_brecha_mensual_pct": 7.5}, params=params_cp
    )
    assert w_no == base

    # valor_bonos sobrepondera el tercio con mayor spread/duración vs mediana
    spreads = {
        "AL29": [1.0] * 11 + [2.2],
        "AL30": [1.0] * 12,
        "GD35": [1.2] * 11 + [0.4],
    }
    w_bonos = seleccionar_pesos_valor_bonos(spreads, ventana_mediana_meses=12, ajuste_pp=5.0)
    assert w_bonos["AL29"] > w_bonos["AL30"] > w_bonos["GD35"]
    assert abs(sum(w_bonos.values()) - 100.0) < 1e-4


def test_correr_desde_datos_mantiene_clasicas_por_defecto_e_incluye_ampliadas() -> None:
    perfil = cargar_perfil()
    # Asegurar que el perfil tiene las reglas fijadas antes del backtest
    assert "reglas" in perfil
    series = {
        "SPY": _serie_sintetica(400.0, 0.25),
        "VEA": _serie_sintetica(45.0, 0.02),
        "QQQ": _serie_sintetica(350.0, 0.28),
        "XLE": _serie_sintetica(80.0, 0.03),
        "GLD": _serie_sintetica(180.0, 0.09),
    }
    for sec in ("XLF", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLK", "XLC"):
        series[sec] = _serie_sintetica(100.0, 0.05)
    efectivo = _serie_sintetica(4.5, 0.0)

    res_clasico = correr_desde_datos(series, efectivo, perfil, incluir_ampliadas=False)
    assert [e["clave"] for e in res_clasico["estrategias"]] == [
        "estrategica_fija",
        "tendencia",
        "momentum_sectores",
        "sp500",
    ]

    res_amp = correr_desde_datos(series, efectivo, perfil, incluir_ampliadas=True)
    claves = {e["clave"] for e in res_amp["estrategias"]}
    assert {"carry_pesos", "valor_bonos", "reparto_igual"} <= claves
    for c in ("carry_pesos", "valor_bonos"):
        item = next(e for e in res_amp["estrategias"] if e["clave"] == c)
        assert item["estado"] in ("aprobada", "desactivada")
