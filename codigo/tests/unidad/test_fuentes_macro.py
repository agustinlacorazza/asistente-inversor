"""G18: adaptadores de datos macro (IPC de EE. UU. del BLS y Series de Tiempo de datos.gob.ar), sin red."""

from __future__ import annotations

from datetime import date

import pytest
from inversor.adaptadores.fuentes import bls, seriestiempo
from pydantic import ValidationError

BLS = {
    "status": "REQUEST_SUCCEEDED",
    "message": [],
    "Results": {
        "series": [
            {
                "seriesID": "CUUR0000SA0",
                "data": [
                    {"year": "2026", "period": "M11", "periodName": "November", "value": "326.5", "footnotes": [{}]},
                    {"year": "2026", "period": "M10", "periodName": "October", "value": "325.8", "footnotes": [{}]},
                    {"year": "2025", "period": "M13", "periodName": "Annual", "value": "315.0", "footnotes": [{}]},
                    {"year": "2025", "period": "M11", "periodName": "November", "value": "317.0", "footnotes": [{}]},
                    {"year": "2025", "period": "M10", "periodName": "October", "value": "-", "footnotes": [{}]},
                ],
            }
        ]
    },
}

SERIES = {
    "data": [["2026-09-01", 151.2], ["2026-10-01", 152.0], ["2026-11-01", None], ["2026-12-01", 153.4]],
    "meta": [{}, {"field": {"id": "emae"}}],
    "params": {"ids": "x"},
}


class TestBLS:
    def test_convierte_a_puntos_mensuales_y_descarta_anuales_y_vacios(self, monkeypatch):
        monkeypatch.setattr(bls, "pedir", lambda *a, **k: BLS)
        puntos = bls.ipc_eeuu(date(2025, 1, 1))
        assert puntos == [
            (date(2025, 11, 1), 317.0),
            (date(2026, 10, 1), 325.8),
            (date(2026, 11, 1), 326.5),
        ]

    def test_una_respuesta_fallida_es_error(self):
        with pytest.raises(ValidationError):
            bls._validar_bls({"status": "REQUEST_NOT_PROCESSED", "message": ["x"], "Results": {}})


class TestSeriesDeTiempo:
    def test_descarta_los_valores_vacios(self, monkeypatch):
        monkeypatch.setattr(seriestiempo, "pedir", lambda *a, **k: SERIES)
        assert seriestiempo.serie("x", date(2026, 1, 1)) == [
            (date(2026, 9, 1), 151.2),
            (date(2026, 10, 1), 152.0),
            (date(2026, 12, 1), 153.4),
        ]

    def test_exige_la_lista_data(self):
        with pytest.raises(ValidationError):
            seriestiempo._validar_serie({"meta": []})

    def test_la_url_lleva_el_id_el_desde_y_el_limite(self, monkeypatch):
        vistas = []
        monkeypatch.setattr(seriestiempo, "pedir", lambda url, **k: vistas.append(url) or SERIES)
        seriestiempo.serie("143.3_NO_PR_2004_A_21", date(2020, 1, 1))
        assert "ids=143.3_NO_PR_2004_A_21" in vistas[0]
        assert "start_date=2020-01-01" in vistas[0]
        assert vistas[0].startswith("https://apis.datos.gob.ar/series/api/series")
