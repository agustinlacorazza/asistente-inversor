"""Pruebas parametrizadas de cronogramas y validación de prospectos (`v4` §4.1)."""

from __future__ import annotations

import pytest
from inversor.config.carga import config
from inversor.dominio.renta_fija.flujos import flujos

BONOS_USD = tuple(sorted(config("bonos")["bonos"].keys()))
AMPLIADOS = config("bonos").get("instrumentos_ampliados", {})


@pytest.mark.parametrize("ticker", BONOS_USD)
def test_cronogramas_soberanos_suman_100_y_fechas_en_orden(ticker: str) -> None:
    datos = config("bonos")
    cron = datos["cronogramas"][datos["bonos"][ticker]["cronograma"]]
    lista = flujos(ticker, datos)
    assert lista, f"{ticker} no devolvió flujos"

    suma_amort = sum(f["capital"] for f in lista)
    assert suma_amort == pytest.approx(100.0, abs=1e-9)

    fechas = [f["fecha"] for f in lista]
    assert fechas == sorted(fechas)
    for f in lista:
        assert f["fecha"].month in (1, 7)
        assert f["fecha"].day == 9

    assert lista[0]["interes"] >= 0
    assert lista[-1]["capital"] > 0
    assert len(cron["cupones"]) >= 1


def test_instrumentos_ampliados_sin_prospecto_quedan_sin_cronograma() -> None:
    assert AMPLIADOS, "Debe existir instrumentos_ampliados en codigo/config/bonos.json"
    for ticker, cfg in AMPLIADOS.items():
        if not cfg.get("fuente") or not cfg.get("flujos"):
            assert cfg.get("verificado") is False, f"{ticker} sin fuente/flujos no puede figurar verificado"
