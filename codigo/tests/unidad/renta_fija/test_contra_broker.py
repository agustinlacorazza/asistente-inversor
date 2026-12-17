"""Calibración contra referencias cargadas manualmente de un broker (`v4` §4.1)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from inversor.config.carga import config
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.dominio.renta_fija.rendimiento import analizar

REF_PATH = Path(__file__).with_name("referencias_broker.json")


def test_contra_broker_tir_y_paridad() -> None:
    datos = json.loads(REF_PATH.read_text(encoding="utf-8"))
    refs = datos.get("referencias", [])
    if not refs:
        pytest.skip("cargá referencias de tu broker en referencias_broker.json")

    bonos_datos = config("bonos")
    for item in refs:
        liq = liquidacion(date.fromisoformat(item["fecha"]), bonos_datos["feriados_fijos"])
        m = analizar(item["ticker"], float(item["precio_usd"]), liq, bonos_datos)
        assert abs(m["tir"] * 10000 - float(item["tir_pct"]) * 100) <= 5.0
        if item.get("paridad_pct") is not None:
            assert abs(m["paridad"] * 100 - float(item["paridad_pct"])) <= 0.1
