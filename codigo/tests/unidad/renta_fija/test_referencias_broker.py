"""Verificación externa de TIR y paridad contra pantalla de broker (`05` §2)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from inversor.config.carga import config
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.dominio.renta_fija.rendimiento import analizar

REF_PATH = Path(__file__).with_name("referencias_broker.json")


def test_tir_coincide_con_referencias_de_broker():
    datos = json.loads(REF_PATH.read_text(encoding="utf-8"))
    refs = datos.get("referencias", [])
    if not refs:
        pytest.skip("pendiente de datos reales del broker en referencias_broker.json")

    bonos_datos = config("bonos")
    for item in refs:
        liq = liquidacion(date.fromisoformat(item["fecha"]), bonos_datos["feriados_fijos"])
        m = analizar(item["ticker"], float(item["precio_usd"]), liq, bonos_datos)
        assert abs(m["tir"] * 100 - float(item["tir_pct"])) <= 0.15
