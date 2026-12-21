"""G11: los bonos CER entran solos a la clase «pesos» desde ArgentinaDatos (sin cargar cronogramas a mano).

La fuente da por bono el precio, la TIR (real, sobre CER), el vencimiento y el volumen nominal. La clase «pesos» elige
entre la mejor letra y el mejor bono CER por rendimiento real anual; el riesgo de la clase no cambia.
"""

from __future__ import annotations

from datetime import date

import pytest
from inversor.adaptadores.fuentes import argentinadatos
from inversor.adaptadores.fuentes.argentinadatos import _validar_bonos_cer
from inversor.dominio.pesos.cer import bonos_cer_desde_datos
from inversor.dominio.planes.mercado import Dia
from pydantic import ValidationError

HOY = date(2026, 12, 17)
MINIMO = 1_000_000_000

OBJETO = {
    "fechaActualizacion": "2026-12-18T01:40:13.538Z",
    "bonos": [
        {
            "ticker": "TZXA7",
            "precioArs": 132.4,
            "tirPorcentaje": 5.95,
            "fechaVencimiento": "2027-04-30",
            "volumen": 7_909_549_465,
        },
        {"ticker": "X29E7", "precioArs": 107.67, "tirPorcentaje": 27.91, "fechaVencimiento": "2027-01-29"},
        {"ticker": "DICPD", "precioArs": 29.9, "tirPorcentaje": 0, "fechaVencimiento": "2034-01-02", "volumen": 0},
        {"ticker": "VIEJO", "precioArs": 100.0, "tirPorcentaje": 6.0, "fechaVencimiento": "2026-11-09"},
    ],
}


class TestFuente:
    def test_acepta_el_objeto_actual(self):
        assert _validar_bonos_cer(OBJETO).bonos[0].ticker == "TZXA7"

    def test_rechaza_un_bono_sin_ticker(self):
        with pytest.raises(ValidationError):
            _validar_bonos_cer({"bonos": [{"precioArs": 1.0}]})

    def test_bonos_cer_devuelve_el_objeto(self, monkeypatch):
        monkeypatch.setattr(argentinadatos, "pedir", lambda *a, **k: OBJETO)
        assert argentinadatos.bonos_cer()["bonos"][0]["ticker"] == "TZXA7"


class TestDesdeDatos:
    def test_calcula_dias_tir_real_y_volumen_en_pesos(self):
        b = {x["ticker"]: x for x in bonos_cer_desde_datos(HOY, OBJETO)}["TZXA7"]
        assert b["dias"] == (date(2027, 4, 30) - HOY).days
        assert b["tir_real"] == pytest.approx(0.0595)
        assert b["volumen"] == pytest.approx(7_909_549_465 * 132.4 / 100)
        assert b["precio"] == 132.4

    def test_descarta_los_vencidos_y_la_tir_cero(self):
        tickers = {x["ticker"] for x in bonos_cer_desde_datos(HOY, OBJETO)}
        assert "VIEJO" not in tickers and "DICPD" not in tickers

    def test_descarta_la_tir_que_no_parece_real(self):
        # X29E7 viene con 27,9 %: es la tasa nominal de una letra, no un rendimiento real sobre CER.
        assert "X29E7" not in {x["ticker"] for x in bonos_cer_desde_datos(HOY, OBJETO)}

    def test_sin_foto_no_hay_bonos(self):
        assert bonos_cer_desde_datos(HOY, None) == []
        assert bonos_cer_desde_datos(HOY, {"bonos": []}) == []


def _cer(ticker, dias, tir=0.06, volumen=5e10, precio=130.0):
    return {
        "ticker": ticker,
        "vence": "2027-04-30",
        "dias": dias,
        "tir_real": tir,
        "volumen": volumen,
        "precio": precio,
    }


def _letra(ticker, dias, tea=0.28):
    return {
        "ticker": ticker,
        "vence": "2027-02-26",
        "dias": dias,
        "tem": 0.02,
        "tea": tea,
        "tna": 0.25,
        "volumen": 5e10,
        "precio": 103.0,
    }


def _dia(letras, cer, inflacion_mensual=0.0177):
    d = Dia.__new__(Dia)
    d.hoy = HOY
    d.perfil = {"pesos": {"volumen_minimo_ars": MINIMO}}
    d.pesos = {"letras": letras, "cer": cer}
    d.inflacion_mensual = inflacion_mensual
    d.tna_caucion = None
    d.costos = {"pesos": 0.012}
    d.cfg = {}
    d._ultimas_fotos = lambda panel, n: []
    return d


def _elegido(dia, meses):
    dentro, faltan = {}, {}
    dia._letra(dentro, faltan, meses)
    return dentro, faltan


class TestEleccion:
    def test_gana_el_bono_cer_si_rinde_mas_en_real(self):
        # La letra vence a los 70 días y después la plata queda quieta; el CER rinde 6 % real casi hasta el final.
        dentro, _ = _elegido(_dia([_letra("S26F7", 70)], [_cer("TZXA7", 134)]), 6)
        assert dentro["pesos"][0]["ticker"] == "TZXA7"

    def test_gana_la_letra_si_rinde_mas_en_real(self):
        dentro, _ = _elegido(_dia([_letra("S26F7", 175, tea=0.34)], [_cer("TZXA7", 134, tir=0.04)]), 6)
        assert dentro["pesos"][0]["ticker"] == "S26F7"

    def test_sin_letras_entra_el_bono_cer_y_la_clase_no_queda_vacia(self):
        dentro, faltan = _elegido(_dia([], [_cer("TZXA7", 134)]), 6)
        assert faltan == {} and dentro["pesos"][0]["ticker"] == "TZXA7"

    def test_sin_bonos_cer_todo_sigue_como_antes(self):
        dentro, _ = _elegido(_dia([_letra("S26F7", 70)], []), 3)
        assert dentro["pesos"][0]["ticker"] == "S26F7"
        dentro, faltan = _elegido(_dia([_letra("S26F7", 70)], []), 6)
        assert dentro["pesos"][0]["ticker"] == "S26F7" and faltan == {}

    def test_el_bono_cer_tiene_la_misma_interfaz_que_una_letra(self):
        dentro, _ = _elegido(_dia([], [_cer("TZXA7", 134, tir=0.06)]), 6)
        i = dentro["pesos"][0]
        assert i["unidad"] == "nominal" and i["precio_ars"] == pytest.approx(1.30)
        assert i["dias"] == 134 and i["vence"] == "2027-04-30"
        # La tasa nominal equivalente es la real más la inflación esperada: así lo que sobra es la tasa real.
        inflacion_anual = (1 + 0.0177) ** 12 - 1
        assert i["tea"] == pytest.approx((1.06) * (1 + inflacion_anual) - 1)

    def test_el_volumen_minimo_tambien_vale_para_el_bono_cer(self):
        dentro, faltan = _elegido(_dia([], [_cer("TZXA7", 134, volumen=1e6)]), 6)
        assert dentro == {} and "pesos" in faltan

    def test_no_elige_un_bono_que_vence_mucho_despues_del_plazo(self):
        # A 3 meses (90 días) un bono que vence en 300 días obligaría a venderlo con riesgo de precio.
        dentro, faltan = _elegido(_dia([], [_cer("TZXS7", 300)]), 3)
        assert dentro == {} and "pesos" in faltan

    def test_acepta_un_bono_que_vence_poco_despues_del_plazo(self):
        # A 3 meses, uno que vence 14 días después: la duración sobrante es chica.
        dentro, _ = _elegido(_dia([], [_cer("TZXM7", 104)]), 3)
        assert dentro["pesos"][0]["ticker"] == "TZXM7"

    def test_dentro_de_las_cer_prefiere_el_que_vence_cerca_del_plazo_y_rinde_mas(self):
        cer = [_cer("CORTO", 40, tir=0.09), _cer("JUSTO", 160, tir=0.06), _cer("JUSTO2", 150, tir=0.09)]
        dentro, _ = _elegido(_dia([], cer), 6)
        assert dentro["pesos"][0]["ticker"] == "JUSTO2"


class TestCostos:
    def test_el_costo_pesa_en_la_eleccion_el_que_vence_despues_paga_la_venta(self):
        # A 3 meses (90 días): el que vence a los 100 rinde un poco más en bruto, pero hay que venderlo (costo entero);
        # el que vence a los 85 se tiene hasta el vencimiento (mitad de costo).
        cer = [_cer("VENDER", 100, tir=0.0615), _cer("RETENER", 85, tir=0.06)]
        dentro, _ = _elegido(_dia([], cer), 3)
        assert dentro["pesos"][0]["ticker"] == "RETENER"
