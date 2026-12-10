"""Pruebas de agenda verificada (`agenda.json` + pagos de `bonos.json`) y series en `tablero.py` (E25)."""

from __future__ import annotations

from datetime import date

import pytest
from inversor.config import carga
from inversor.config.modelos_observatorio import CatalogoAgenda
from inversor.dominio.mercado.tablero import INDICADORES
from inversor.dominio.observatorio.agenda import construir_agenda
from pydantic import ValidationError


def test_agenda_config_valida_y_series_existen_en_tablero():
    agenda_cfg = carga.cargar_agenda()
    assert isinstance(agenda_cfg, CatalogoAgenda)

    series_tablero = {f"ar.{x[0]}" for x in INDICADORES["argentina"]} | {f"mundo.{x[0]}" for x in INDICADORES["mundo"]}
    ejes = carga.cargar_ejes()
    for eje in ejes.ejes:
        for serie in eje.series:
            assert serie in series_tablero, f"Serie desconocida en {eje.id}: {serie}"


def test_agenda_rechaza_url_no_https_o_eje_invalido():
    with pytest.raises(ValidationError):
        CatalogoAgenda.model_validate(
            {
                "version": 1,
                "eventos": [
                    {
                        "fecha": "2027-01-15",
                        "tipo": "reunion_banco_central",
                        "titulo": "Reunion FOMC prueba",
                        "eje": "MU-FED",
                        "fuente": "Reserva Federal",
                        "referencia": "http://insegura.test/calendario",
                    }
                ],
            }
        )


def test_construir_agenda_combina_eventos_y_pagos_de_bonos_determinista():
    eventos_cfg = [
        {
            "fecha": date(2027, 1, 28),
            "tipo": "reunion_banco_central",
            "titulo": "Decisión de tasas (ejemplo inventado)",
            "eje": "MU-FED",
            "fuente": "Reserva Federal",
            "referencia": "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",
        },
        {
            "fecha": date(2027, 3, 5),
            "tipo": "dato_publicado",
            "titulo": "Evento fuera de ventana",
            "eje": "AR-INF",
            "fuente": "INDEC",
            "referencia": "https://www.indec.gob.ar/",
        },
    ]
    bonos_cfg = carga.config("bonos")

    salida = construir_agenda(
        desde=date(2026, 12, 10),
        hasta=date(2027, 2, 1),
        eventos_config=eventos_cfg,
        bonos_datos=bonos_cfg,
    )
    tipos = {e["tipo"] for e in salida}
    assert "reunion_banco_central" in tipos
    assert "pago_bono" in tipos
    assert all(date(2026, 12, 10) <= date.fromisoformat(e["fecha"]) <= date(2027, 2, 1) for e in salida)
    pago_ene = next(e for e in salida if e["tipo"] == "pago_bono")
    assert pago_ene["fecha"] == "2027-01-09"
    assert pago_ene["eje"] == "AR-DEU"
    assert "sec.gov" in pago_ene["referencia"]

    solo_fed = construir_agenda(
        desde=date(2026, 12, 10),
        hasta=date(2027, 2, 1),
        eventos_config=eventos_cfg,
        bonos_datos=bonos_cfg,
        eje="MU-FED",
    )
    assert len(solo_fed) == 1
    assert solo_fed[0]["eje"] == "MU-FED"
