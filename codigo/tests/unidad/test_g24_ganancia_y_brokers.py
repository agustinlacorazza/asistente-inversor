"""G24: ganancia esperada del aporte y costos con varios brokers. Casos del Economista (`g24_casos_economista.md`).

EJEMPLO INVENTADO: los brokers `BRK_A`, `BRK_B`, `BRK_C`, `BRK_S`, `BRK_T`, los tickers `SPY`, `QQQ`, `LT03`, `XB01` y
todos los porcentajes de este archivo son datos sintéticos de prueba. No son datos de mercado ni de la persona.
Los valores esperados son los del Economista (aritmética a mano): si algo no da, se sospecha del código.
"""

from __future__ import annotations

import copy
import itertools
import math
import random
from decimal import Decimal

import pytest
from inversor.aplicacion.aprobacion_decision import brokers_de, evaluar_y_comparar_aprobacion
from inversor.aplicacion.contexto_decision import _armar_planes_contexto
from inversor.dominio.cartera.compras_multibroker import compras_multibroker
from inversor.dominio.costos.calculo import _arancel_efectivo, broker_mas_barato, costo_operacion
from inversor.dominio.costos.comparar_brokers import comparar_brokers, normalizar_seleccion
from inversor.dominio.costos.tarifas import tramo_menor_volumen
from inversor.dominio.planes.ganancia import (
    evaluar_contra_inflacion,
    ganancia_esperada,
    pesos_de_compra,
)
from inversor.dominio.riesgo.escenarios import CLASES

from tests.datos_sinteticos import paquete_g23 as g
from tests.datos_sinteticos.catalogo_g24 import _broker, _com
from tests.datos_sinteticos.catalogo_g24 import catalogo as _catalogo

I = {c: k for k, c in enumerate(CLASES)}  # noqa: E741

# --------------------------------------------------------------------------------------------------------------------
# 1. Ganancia esperada
# --------------------------------------------------------------------------------------------------------------------


def _contra(esperado, p10, p90, inflacion, liquidez, *, estimado=False, fuente="REM del BCRA (ejemplo inventado)"):
    return {
        "esperado": esperado,
        "p10": p10,
        "p90": p90,
        "inflacion": inflacion,
        "liquidez": liquidez,
        "rango_estimado": estimado,
        "en_pesos_reales": not estimado,
        "supuesto": "ejemplo inventado",
        "fuente": fuente,
        "prob_perder": 0.2,
    }


class TestGananciaEsperada:
    def test_g1a_moderado_3_esperado_positivo(self):
        r = ganancia_esperada(1_000_000, _contra(0.0057, -0.0130, 0.01505, 0.061208, 0.0030), plazo_meses=3)
        assert r["estado"] == "ok"
        assert r["ganancia_ars"] == 5700
        assert r["titulo"] == "ganancia" and r["comparacion"] == "por_encima" and r["tono"] == "neutral"
        assert r["plazo_meses"] == 3
        assert r["rango"] == {"p10_ars": -13000, "p90_ars": 15050, "estimado": False}
        assert r["nominal"] == {"ganancia_ars": 67257, "p10_ars": 47412, "p90_ars": 77179}
        assert r["solo_inflacion_ars"] == 61208
        assert r["liquidez"] == {"sola_ars": 3000, "reparto_suma_ars": 2700}
        assert r["fuente_inflacion"] == "REM del BCRA (ejemplo inventado)"
        # I-G1: nominal(esperado) = aporte × inflación + ganancia × (1 + inflación), ± 1 peso
        assert abs(r["nominal"]["ganancia_ars"] - (61208 + 5700 * 1.061208)) <= 1
        # lo que tiene que fallar: el nominal por el real, o restarle la liquidez al titular
        assert r["ganancia_ars"] not in (67257, 2700)

    def test_g1b_largo_con_otro_aporte(self):
        r = ganancia_esperada(500_000, _contra(0.0381, -0.0477, 0.0810, 0.268242, 0.0120), plazo_meses=12)
        assert r["ganancia_ars"] == 19050
        assert r["rango"] == {"p10_ars": -23850, "p90_ars": 40500, "estimado": False}
        assert r["nominal"] == {"ganancia_ars": 158281, "p10_ars": 103873, "p90_ars": 185485}
        assert r["solo_inflacion_ars"] == 134121
        assert r["liquidez"] == {"sola_ars": 6000, "reparto_suma_ars": 13050}
        assert r["plazo_meses"] == 12

    def test_g1c_esperado_negativo_no_dice_ganancia(self):
        r = ganancia_esperada(
            1_000_000, _contra(-0.0026, -0.0050, -0.0014, 0.061208, -0.0030), plazo_meses=3, justificado=False
        )
        assert r["ganancia_ars"] == -2600
        assert r["titulo"] == "resultado" and r["comparacion"] == "por_debajo" and r["tono"] == "neutral"
        assert r["rango"] == {"p10_ars": -5000, "p90_ars": -1400, "estimado": False}
        assert r["nominal"] == {"ganancia_ars": 58449, "p10_ars": 55902, "p90_ars": 59722}  # nominal positivo
        assert r["liquidez"] == {"sola_ars": -3000, "reparto_suma_ars": 400}

    def test_g1c2_esperado_cero(self):
        r = ganancia_esperada(1_000_000, _contra(0.0, 0.0, 0.0, 0.061208, 0.0), plazo_meses=3)
        assert r["ganancia_ars"] == 0 and str(r["ganancia_ars"]) == "0"
        assert r["titulo"] == "resultado" and r["comparacion"] == "igual"

    def test_i_g7_sin_justificar_nunca_dice_ganancia(self):
        r = ganancia_esperada(1_000_000, _contra(0.0057, -0.01, 0.02, 0.06, 0.003), plazo_meses=3, justificado=False)
        assert r["titulo"] == "resultado"

    def test_g1d_mundo_en_dolares_el_rango_se_desplaza(self):
        # p = [0.1, 0.5, 0.4], R (dólares) en la clase 0: p10 = -0,04, p90 = 0,08, esperado en dólares 0,03
        escenarios = {"R": [[-0.04] + [0.0] * 9, [0.004] + [0.0] * 9, [0.08] + [0.0] * 9], "p": [0.1, 0.5, 0.4]}
        real = {
            "por_clase": [0.0100] + [0.0] * 8 + [0.0030],
            "inflacion": 0.126162,
            "supuesto": "ejemplo inventado",
            "en_pesos_reales": False,
        }
        pesos = [100.0] + [0.0] * 9
        contra = evaluar_contra_inflacion(escenarios, pesos, real, fuente="REM del BCRA (ejemplo inventado)")
        assert contra["esperado"] == pytest.approx(0.0100)
        assert contra["rango_estimado"] is True
        assert contra["p10"] == pytest.approx(-0.06) and contra["p90"] == pytest.approx(0.06)
        r = ganancia_esperada(800_000, contra, plazo_meses=6)
        assert r["ganancia_ars"] == 8000  # el real, no el 0,0300 de dólares
        assert r["rango"] == {"p10_ars": -48000, "p90_ars": 48000, "estimado": True}
        assert r["nominal"] == {"ganancia_ars": 109939, "p10_ars": 46874, "p90_ars": 154985}
        assert r["rango"]["p10_ars"] != -32000 and r["rango"]["p90_ars"] != 64000  # sin desplazar sería descentrado

    def test_g1e1_sin_contra_inflacion_es_sd(self):
        r = ganancia_esperada(1_000_000, None, plazo_meses=3)
        assert r["estado"] == "sd" and r["motivo"] == "sin_escenarios"
        assert "ganancia_ars" not in r

    def test_g1e1_sin_plan_es_sd(self):
        assert ganancia_esperada(1_000_000, None, plazo_meses=None)["motivo"] == "sin_plan"

    def test_g1e2_sin_inflacion_en_pesos_reales_muestra_el_real_sin_nominal(self):
        r = ganancia_esperada(1_000_000, _contra(0.0057, -0.013, 0.015, None, 0.003), plazo_meses=3)
        assert r["estado"] == "ok" and r["ganancia_ars"] == 5700
        assert r["nominal"] is None and r["solo_inflacion_ars"] is None and r["inflacion"] is None

    def test_g1e2_sin_inflacion_en_dolares_es_sd(self):
        r = ganancia_esperada(1_000_000, _contra(0.0057, -0.013, 0.015, None, 0.003, estimado=True), plazo_meses=3)
        assert r["estado"] == "sd" and r["motivo"] == "sin_inflacion_esperada"

    @pytest.mark.parametrize("aporte", [None, "", 0, "0", -1000, "abc"])
    def test_g1e3_sin_aporte_es_sd_y_no_cero(self, aporte):
        r = ganancia_esperada(aporte, _contra(0.0057, -0.01, 0.02, 0.06, 0.003), plazo_meses=3)
        assert r["estado"] == "sd" and r["motivo"] == "sin_aporte"

    @pytest.mark.parametrize("campo", ["esperado", "p10", "p90", "inflacion", "liquidez"])
    @pytest.mark.parametrize("malo", [math.nan, math.inf, -math.inf])
    def test_g1e5_nan_o_infinito_es_sd_y_no_se_rompe(self, campo, malo):
        contra = _contra(0.0057, -0.01, 0.02, 0.06, 0.003)
        contra[campo] = malo
        r = ganancia_esperada(1_000_000, contra, plazo_meses=3)
        assert r["estado"] == "sd" and r["motivo"] == "dato_no_finito"

    def test_g1e6_sin_percentiles_el_titular_vale_y_el_rango_es_sd(self):
        contra = _contra(0.0057, None, None, 0.061208, 0.003)
        r = ganancia_esperada(1_000_000, contra, plazo_meses=3)
        assert r["ganancia_ars"] == 5700 and r["rango"] is None and r["nominal"]["p10_ars"] is None
        assert r["nominal"]["ganancia_ars"] == 67257

    @pytest.mark.parametrize(
        ("aporte", "esperado", "mostrado"),
        [
            (1000, 0.0057, 6),
            (500, 0.0050, 2),  # mitad al par
            (700, 0.0050, 4),
            (500, -0.0050, -2),
            (1000, 0.0004, 0),
            (1000, -0.0004, 0),  # nunca «−$ 0»
            (25_000_000, 0.0057, 142_500),
            (1_000_000_000, 0.0381, 38_100_000),
        ],
    )
    def test_1_7_redondeo(self, aporte, esperado, mostrado):
        r = ganancia_esperada(aporte, _contra(esperado, -0.01, 0.02, 0.06, 0.003), plazo_meses=3)
        assert r["ganancia_ars"] == mostrado
        assert isinstance(r["ganancia_ars"], int) and str(r["ganancia_ars"]) == str(mostrado)

    def test_g1f_el_promedio_puede_quedar_fuera_del_rango(self):
        escenarios = {"R": [[-0.01] + [0.0] * 9, [0.15] + [0.0] * 9], "p": [0.92, 0.08]}
        real = {"por_clase": [0.0] * 10, "inflacion": 0.061208, "supuesto": "x", "en_pesos_reales": True}
        contra = evaluar_contra_inflacion(escenarios, [100.0] + [0.0] * 9, real)
        r = ganancia_esperada(1_000_000, contra, plazo_meses=3)
        assert r["ganancia_ars"] == 2800
        assert r["rango"] == {"p10_ars": -10000, "p90_ars": -10000, "estimado": False}
        assert r["promedio_fuera_de_rango"] is True

    def test_i_g3_lineal_en_el_aporte_y_i_g5_determinista(self):
        azar = random.Random(24)
        for _ in range(200):
            esperado = azar.uniform(-0.05, 0.12)
            contra = _contra(
                esperado, esperado - 0.02, esperado + 0.03, azar.uniform(0.0, 0.4), azar.uniform(-0.01, 0.03)
            )
            aporte = azar.randrange(1000, 50_000_000, 1000)
            uno = ganancia_esperada(aporte, contra, plazo_meses=6)
            dos = ganancia_esperada(2 * aporte, contra, plazo_meses=6)
            assert abs(dos["ganancia_ars"] - 2 * uno["ganancia_ars"]) <= 1
            assert ganancia_esperada(aporte, contra, plazo_meses=6) == uno
            nominal = uno["nominal"]["ganancia_ars"]
            assert abs(nominal - (uno["solo_inflacion_ars"] + uno["ganancia_ars"] * (1 + contra["inflacion"]))) <= 1.5
            assert uno["rango"]["p10_ars"] <= uno["rango"]["p90_ars"]


# --------------------------------------------------------------------------------------------------------------------
# OG-1: la ganancia es la del aporte, con los pesos de lo que se compra
# --------------------------------------------------------------------------------------------------------------------


def _filas_2_clases():
    return [
        {"ticker": "SPY", "clase": "mercado_amplio", "peso": 50.0},
        {"ticker": "LIQUIDEZ", "clase": "liquidez", "peso": 50.0},
    ]


class TestPesosDeLaCompra:
    def test_g1g_el_aporte_que_va_entero_a_liquidez_rinde_la_liquidez(self):
        escenarios = {"R": [[0.02] + [0.0] * 8 + [0.003]], "p": [1.0]}
        real = {"por_clase": [0.02] + [0.0] * 8 + [0.003], "inflacion": 0.06, "supuesto": "x", "en_pesos_reales": True}
        objetivo = [50.0] + [0.0] * 8 + [50.0]
        incorrecto = evaluar_contra_inflacion(escenarios, objetivo, real)
        assert ganancia_esperada(1_000_000, incorrecto, plazo_meses=3)["ganancia_ars"] == 11500
        compra = [
            {"ticker": "SPY", "lado": "compra", "cantidad": 0, "monto": "0.00"},
            {"ticker": "LIQUIDEZ", "lado": "compra", "cantidad": None, "monto": "1000000.00"},
        ]
        pesos, motivo = pesos_de_compra(compra, _filas_2_clases(), 1_000_000)
        assert motivo is None and pesos[I["liquidez"]] == 100.0 and pesos[I["mercado_amplio"]] == 0.0
        correcto = evaluar_contra_inflacion(escenarios, pesos, real)
        assert ganancia_esperada(1_000_000, correcto, plazo_meses=3)["ganancia_ars"] == 3000

    def test_lo_no_invertido_queda_como_liquidez(self):
        compra = [
            {"ticker": "SPY", "lado": "compra", "cantidad": 3, "monto": "300000.00"},
            {"ticker": "LIQUIDEZ", "lado": "compra", "cantidad": None, "monto": "690000.00"},
        ]
        pesos, _ = pesos_de_compra(compra, _filas_2_clases(), 1_000_000)  # 10.000 se fueron en costos
        assert pesos[I["mercado_amplio"]] == 30.0 and pesos[I["liquidez"]] == 70.0
        assert sum(pesos) == pytest.approx(100.0)

    def test_con_ventas_la_ganancia_del_aporte_es_sd(self):
        compra = [
            {"ticker": "SPY", "lado": "venta", "cantidad": -5, "monto": "50000.00"},
            {"ticker": "LIQUIDEZ", "lado": "compra", "cantidad": None, "monto": "1000000.00"},
        ]
        assert pesos_de_compra(compra, _filas_2_clases(), 1_000_000) == (None, "rebalanceo_con_ventas")
        r = ganancia_esperada(1_000_000, None, plazo_meses=3, motivo_sd="rebalanceo_con_ventas")
        assert r["estado"] == "sd" and r["motivo"] == "rebalanceo_con_ventas"

    def test_ticker_sin_clase_o_compra_mayor_al_aporte_no_se_inventa(self):
        raro = [{"ticker": "XYZ", "lado": "compra", "cantidad": 1, "monto": "10.00"}]
        assert pesos_de_compra(raro, _filas_2_clases(), 1000) == (None, "sin_pesos_de_compra")
        grande = [{"ticker": "SPY", "lado": "compra", "cantidad": 1, "monto": "2000.00"}]
        assert pesos_de_compra(grande, _filas_2_clases(), 1000) == (None, "sin_pesos_de_compra")
        assert pesos_de_compra([], _filas_2_clases(), 0) == (None, "sin_aporte")


# --------------------------------------------------------------------------------------------------------------------
# 2. Costos con varios brokers (catálogo del fixture, §2.1)
# --------------------------------------------------------------------------------------------------------------------


CLASE_COSTO = {"SPY": "cedear", "QQQ": "cedear", "LT03": "letras", "XB01": "bonos"}


def _items(**montos):
    base = {"SPY": 400_000, "QQQ": 100_000, "LT03": 200_000, "XB01": 100_000, "LIQUIDEZ": 200_000}
    base.update(montos)
    return [{"ticker": t, "lado": "compra", "monto": f"{m:.2f}"} for t, m in base.items() if m]


def _comparar(items, ids, aporte=1_000_000, *, principal=None, catalogo=None, propias=(), tarifario=(), planes=None):
    cat = catalogo or _catalogo()
    seleccion = normalizar_seleccion(ids, list(cat["brokers"]))
    return comparar_brokers(
        items,
        CLASE_COSTO,
        aporte,
        seleccion,
        principal=principal,
        planes=planes or {},
        catalogo=cat,
        comisiones_propias=propias,
        tarifario=tarifario,
    )


def _totales(res):
    return {c["broker"]: c["total_ars"] for c in res["costos_por_broker"]}


class TestCostosPorBroker:
    def test_2_2_costo_linea_por_linea(self):
        res = _comparar(_items(), ["BRK_A", "BRK_B", "BRK_C"])
        por = {c["broker"]: c for c in res["costos_por_broker"]}
        assert [x["total"] for x in por["BRK_A"]["lineas"]] == ["2662.00", "665.50", "486.42", "617.10"]
        assert por["BRK_A"]["total_ars"] == "4431.02" and por["BRK_A"]["pct_aporte"] == "0.44"
        assert [x["total"] for x in por["BRK_B"]["lineas"]] == ["1936.00", "1815.00", "363.00", "1815.00"]
        assert [x["minimo_actuo"] for x in por["BRK_B"]["lineas"]] == [False, True, False, True]
        assert por["BRK_B"]["total_ars"] == "5929.00" and por["BRK_B"]["pct_aporte"] == "0.59"
        assert [x["total"] for x in por["BRK_C"]["lineas"]] == ["2904.00", "726.00", "486.42", "677.60"]
        assert por["BRK_C"]["total_ars"] == "4794.02" and por["BRK_C"]["pct_aporte"] == "0.48"
        assert por["BRK_C"]["incierto"] is True and por["BRK_A"]["incierto"] is False
        assert por["BRK_C"]["solo_comisiones_ars"] == "3700.00"  # el piso de C-2: solo comisiones

    def test_c1_tres_brokers_uno_sin_dato(self):
        res = _comparar(_items(), ["BRK_A", "BRK_B", "BRK_S"], principal="BRK_B")
        assert [c["broker"] for c in res["costos_por_broker"]] == ["BRK_A", "BRK_B", "BRK_S"]
        assert _totales(res) == {"BRK_A": "4431.02", "BRK_B": "5929.00", "BRK_S": None}
        assert res["broker_elegido"] == "BRK_A" and res["modo"] == "conviene" and res["sin_dato"] == ["BRK_S"]
        s = res["costos_por_broker"][2]
        assert s["motivo_sd"] == "BRK_S: falta comisión de cedear en el catálogo." and s["pct_aporte"] is None
        assert res["contra_principal"] == {
            "principal": "BRK_B",
            "estado": "mas_caro",
            "diferencia_ars": "1497.98",
            "diferencia_pp": "0.15",
        }
        # que B pierda con un porcentaje de tabla menor: se comparan pesos de la misma lista (mínimos y derechos)
        assert Decimal(_totales(res)["BRK_B"]) > Decimal(_totales(res)["BRK_A"])

    def test_c1_principal_es_el_elegido_o_es_sd_o_no_esta_elegido(self):
        assert (
            _comparar(_items(), ["BRK_A", "BRK_B"], principal="BRK_A")["contra_principal"]["estado"] == "es_el_elegido"
        )
        sd = _comparar(_items(), ["BRK_A", "BRK_B", "BRK_S"], principal="BRK_S")["contra_principal"]
        assert sd["estado"] == "sin_dato" and sd["diferencia_ars"] is None  # no se inventa
        fuera = _comparar(_items(), ["BRK_A", "BRK_B"], principal="BRK_C")["contra_principal"]
        assert fuera["estado"] == "no_elegido" and fuera["diferencia_ars"] is None

    def test_c1_un_solo_broker_no_compara(self):
        res = _comparar(_items(), ["BRK_A"])
        assert res["modo"] == "unico" and res["broker_elegido"] == "BRK_A"
        assert res["costos_por_broker"][0]["total_ars"] == "4431.02"

    def test_c2_incierto_se_propaga_y_se_suma_derechos_e_iva(self):
        res = _comparar(_items(), ["BRK_A", "BRK_C"])
        assert res["broker_elegido"] == "BRK_A" and res["elegido_incierto"] is False
        assert _totales(res) == {"BRK_A": "4431.02", "BRK_C": "4794.02"}

    def test_c2_variante_incierta_que_gana_con_el_peor_supuesto(self):
        cat = _catalogo()
        cat["brokers"]["BRK_C2"] = {
            "nombre": "BRK_C2",
            "planes": _broker(
                _com("0.40", der=None, iva=None), _com("0.15", der=None, iva=None), _com("0.40", der=None, iva=None)
            ),
        }
        res = _comparar(_items(), ["BRK_A", "BRK_C2"], catalogo=cat)
        assert _totales(res)["BRK_C2"] == "3584.02"
        assert res["broker_elegido"] == "BRK_C2" and res["elegido_incierto"] is True
        assert Decimal(_totales(res)["BRK_A"]) - Decimal("3584.02") == Decimal("847.00")

    def test_c2_sin_derechos_de_mercado_todo_broker_que_no_los_incluye_es_sd(self):
        """El estado actual de `comisiones.json` (derechos en null): B (incluye derechos) no puede ganar por default."""
        cat = _catalogo()
        for clase in cat["mercado"]["derechos"].values():
            clase["pct"] = None
        res = _comparar(_items(), ["BRK_A", "BRK_B", "BRK_C"], catalogo=cat)
        totales = _totales(res)
        assert totales["BRK_A"] is None and totales["BRK_C"] is None
        # B los incluye, así que tiene dato... y por eso gana solo: es el falso positivo que el modo cierra
        assert totales["BRK_B"] == "5929.00" and res["modo"] == "entre_los_que_tienen_tarifa"
        assert res["costos_por_broker"][1]["motivo_sd"] == "Faltan derechos de mercado para cedear."

    def test_c3_el_ranking_depende_de_la_lista_pero_la_lista_es_una_sola(self):
        una = _comparar(_items(SPY=400_000, QQQ=0, LT03=0, XB01=0, LIQUIDEZ=600_000), ["BRK_A", "BRK_B"])
        assert _totales(una) == {"BRK_B": "1936.00", "BRK_A": "2662.00"} and una["broker_elegido"] == "BRK_B"
        cuatro_items = [{"ticker": f"CED{i}", "lado": "compra", "monto": "100000.00"} for i in range(4)] + [
            {"ticker": "LIQUIDEZ", "lado": "compra", "monto": "600000.00"}
        ]
        sel = normalizar_seleccion(["BRK_A", "BRK_B"], list(_catalogo()["brokers"]))
        cuatro = comparar_brokers(
            cuatro_items,
            {f"CED{i}": "cedear" for i in range(4)},
            1_000_000,
            sel,
            principal=None,
            planes={},
            catalogo=_catalogo(),
        )
        assert _totales(cuatro) == {"BRK_A": "2662.00", "BRK_B": "7260.00"} and cuatro["broker_elegido"] == "BRK_A"

    def test_c5_todos_es_la_lista_completa_en_cualquier_orden(self):
        ids = ["BRK_A", "BRK_B", "BRK_C", "BRK_S"]
        esperado = _comparar(_items(), [])
        for variante in (ids, list(reversed(ids)), ["todos"], None, ids + ["BRK_A"]):
            assert _comparar(_items(), variante) == esperado
        assert esperado["todos"] is True and esperado["brokers"] == ids

    def test_c5_ids_desconocidos_se_ignoran_y_si_no_queda_ninguno_son_todos(self):
        res = _comparar(_items(), ["XYZ", "BRK_B"])
        assert res["brokers"] == ["BRK_B"] and res["ignorados"] == ["XYZ"] and res["sin_reconocidos"] is False
        res = _comparar(_items(), ["XYZ"])
        assert res["todos"] is True and res["sin_reconocidos"] is True and len(res["brokers"]) == 4

    def test_c5_empate_gana_el_principal_y_si_no_el_primero_del_catalogo(self):
        cat = _catalogo()
        cat["brokers"]["BRK_D"] = copy.deepcopy(cat["brokers"]["BRK_A"])
        cat["brokers"]["BRK_D"]["nombre"] = "BRK_D"
        for orden in (["BRK_A", "BRK_D"], ["BRK_D", "BRK_A"]):
            res = _comparar(_items(), orden, catalogo=cat)
            assert res["broker_elegido"] == "BRK_A" and res["empatados"] == ["BRK_A", "BRK_D"]
            assert [c["broker"] for c in res["costos_por_broker"]] == ["BRK_A", "BRK_D"]
            con_principal = _comparar(_items(), orden, catalogo=cat, principal="BRK_D")
            assert con_principal["broker_elegido"] == "BRK_D"
            assert con_principal["contra_principal"]["estado"] == "es_el_elegido"

    def test_c5_sin_operaciones_no_hay_elegido_ni_cero_falso(self):
        res = _comparar(_items(SPY=0, QQQ=0, LT03=0, XB01=0, LIQUIDEZ=1_000_000), ["BRK_A", "BRK_S"])
        assert res["modo"] == "sin_operaciones" and res["broker_elegido"] is None
        assert _totales(res) == {"BRK_A": "0.00", "BRK_S": "0.00"}

    def test_c6_un_solo_broker_con_dato(self):
        cat = _catalogo()
        cat["brokers"]["BRK_A"]["planes"]["estandar"] = {
            c: _com(None, None, der=None, iva=None) for c in CLASE_COSTO.values()
        }
        solo_b = _comparar(_items(), ["BRK_A", "BRK_B", "BRK_S"], catalogo=cat)
        assert solo_b["broker_elegido"] == "BRK_B"  # el único calculable
        assert solo_b["modo"] == "entre_los_que_tienen_tarifa"  # y el texto no puede decir «conviene»
        assert solo_b["sin_dato"] == ["BRK_A", "BRK_S"]

    def test_c6_ninguno_con_dato(self):
        res = _comparar(_items(), ["BRK_S"])
        assert res["broker_elegido"] is None and res["modo"] == "ninguno"
        assert res["costos_por_broker"][0]["total_ars"] is None and res["costos_por_broker"][0]["pct_aporte"] is None

    def test_sin_catalogo_no_hay_costo_ni_cero(self):
        sel = normalizar_seleccion(["BRK_A"], [])
        res = comparar_brokers(_items(), CLASE_COSTO, 1_000_000, sel, principal=None, planes={}, catalogo=None)
        assert res["broker_elegido"] is None and res["costos_por_broker"] == []


class TestPropiedadesDeBrokers:
    """I-C1 a I-C6 sobre combinaciones del fixture."""

    IDS = ["BRK_A", "BRK_B", "BRK_C", "BRK_S"]

    def test_i_c1_total_es_la_suma_de_las_lineas(self):
        for c in _comparar(_items(), self.IDS)["costos_por_broker"]:
            if c["total_ars"] is None:
                continue
            assert sum(Decimal(x["total"]) for x in c["lineas"]) == Decimal(c["total_ars"])
            for x in c["lineas"]:
                assert Decimal(x["comision"]) + Decimal(x["derechos"]) + Decimal(x["iva"]) == Decimal(x["total"])
                assert Decimal(x["total"]) >= 0

    def test_i_c2_i_c3_i_c4_el_elegido_es_el_minimo_y_los_sin_dato_no_cuentan(self):
        completo = _comparar(_items(), self.IDS)
        elegido = completo["broker_elegido"]
        con_dato = {c["broker"]: Decimal(c["total_ars"]) for c in completo["costos_por_broker"] if c["total_ars"]}
        assert con_dato[elegido] == min(con_dato.values())
        for r in range(1, 5):
            for sub in itertools.combinations(self.IDS, r):
                res = _comparar(_items(), list(sub))
                con = [b for b in sub if b in con_dato]
                if not con:
                    assert res["broker_elegido"] is None
                    continue
                assert res["broker_elegido"] == min(con, key=lambda b: (con_dato[b], self.IDS.index(b)))
                if elegido in sub:
                    assert res["broker_elegido"] == elegido  # I-C4
                # I-C3: sumar o sacar un «s/d» no cambia el elegido ni los costos de los demás
                sin_s = [b for b in sub if b != "BRK_S"]
                if sin_s:
                    otra = _comparar(_items(), sin_s)
                    assert otra["broker_elegido"] == res["broker_elegido"]
                    assert all(_totales(otra)[b] == _totales(res)[b] for b in sin_s)

    def test_i_c6_cualquier_permutacion_da_lo_mismo(self):
        esperado = _comparar(_items(), self.IDS)
        for perm in itertools.permutations(self.IDS):
            assert _comparar(_items(), list(perm)) == esperado

    def test_aleatorio_el_costo_es_el_mismo_para_cualquier_orden_y_nunca_nan(self):
        azar = random.Random(2410)
        for _ in range(100):
            items = _items(SPY=azar.randrange(0, 900_000, 1000), QQQ=azar.randrange(0, 90_000, 1000))
            aporte = sum(Decimal(i["monto"]) for i in items)
            ids = azar.sample(self.IDS, azar.randint(1, 4))
            base = _comparar(items, ids, aporte)
            baraja = list(ids)
            azar.shuffle(baraja)
            assert _comparar(items, baraja, aporte) == base


# --------------------------------------------------------------------------------------------------------------------
# Precedencia de tarifas (B5) y tramos por volumen (C-4)
# --------------------------------------------------------------------------------------------------------------------


def _fila(campo, valor, origen_fecha, *, broker="BRK_X", plan="estandar", clase="cedear", clave="fecha"):
    return {"broker": broker, "plan": plan, "clase": clase, "campo": campo, "valor": valor, clave: origen_fecha}


def _cat_x(com=None, minimo=None):
    cat = _catalogo()
    cat["brokers"]["BRK_X"] = {
        "nombre": "BRK_X",
        "planes": {"estandar": {"cedear": _com(com, minimo, der=False, iva=False)}},
    }
    return cat


class TestPrecedenciaDeTarifas:
    def test_c7_propia_le_gana_al_tarifario_y_al_catalogo(self):
        propia = [_fila("comision_pct", "0.40", "2026-03-01", clave="desde")]
        tarifario = [_fila("comision_pct", "0.50", "2026-12-19")]
        arancel, procs, _ = _arancel_efectivo(_cat_x(), "BRK_X", "estandar", "cedear", propia, tarifario)
        assert arancel["comision_pct"] == "0.40"
        assert procs["comision_pct"].metodo == "comision_propia"
        assert procs["comision_pct"].referencia == "Cargada por vos el 2026-03-01"

    def test_c7_solo_tarifario(self):
        tarifario = [_fila("comision_pct", "0.50", "2026-12-19")]
        arancel, procs, _ = _arancel_efectivo(_cat_x(), "BRK_X", "estandar", "cedear", [], tarifario)
        assert arancel["comision_pct"] == "0.50"
        assert procs["comision_pct"].metodo == "tarifario"
        assert procs["comision_pct"].referencia == "Tarifario de BRK_X al 19/12/2026"

    def test_c7_el_tarifario_le_gana_a_un_valor_cargado_a_mano_en_el_json(self):
        tarifario = [_fila("comision_pct", "0.50", "2026-12-19")]
        arancel, procs, _ = _arancel_efectivo(_cat_x("0.45"), "BRK_X", "estandar", "cedear", [], tarifario)
        assert arancel["comision_pct"] == "0.50" and procs["comision_pct"].metodo == "tarifario"

    def test_c7_nada_es_sd_y_el_json_en_null_no_se_inventa(self):
        d = costo_operacion(1_000_000, "BRK_X", "estandar", "cedear", "compra", _cat_x(None))
        assert d.total_ars is None and "falta comisión" in (d.motivo_sd or "")

    def test_c7_la_precedencia_es_por_campo(self):
        propia = [_fila("minimo_ars", "1000", "2026-03-01", clave="desde")]
        tarifario = [_fila("comision_pct", "0.50", "2026-12-19")]
        arancel, procs, _ = _arancel_efectivo(_cat_x(), "BRK_X", "estandar", "cedear", propia, tarifario)
        assert (arancel["comision_pct"], arancel["minimo_ars"]) == ("0.50", "1000")
        assert procs["comision_pct"].metodo == "tarifario" and procs["minimo_ars"].metodo == "comision_propia"

    def test_un_campo_sin_valor_no_pisa_a_los_de_abajo(self):
        propia = [_fila("comision_pct", None, "2026-03-01", clave="desde")]
        tarifario = [_fila("comision_pct", "0.50", "2026-12-19")]
        assert (
            _arancel_efectivo(_cat_x(), "BRK_X", "estandar", "cedear", propia, tarifario)[0]["comision_pct"] == "0.50"
        )

    def test_otro_broker_otro_plan_u_otra_clase_no_se_mezclan(self):
        tarifario = [
            _fila("comision_pct", "0.50", "2026-12-19", broker="BRK_A"),
            _fila("comision_pct", "9", "x", clase="bonos"),
        ]
        assert _arancel_efectivo(_cat_x(), "BRK_X", "estandar", "cedear", [], tarifario)[0]["comision_pct"] is None

    def test_la_procedencia_del_broker_y_su_fecha_viajan_en_la_comparacion(self):
        cat = _cat_x()
        tarifario = [
            _fila("comision_pct", "0.50", "2026-12-19"),
        ]
        res = _comparar(
            _items(SPY=400_000, QQQ=0, LT03=0, XB01=0, LIQUIDEZ=600_000), ["BRK_X"], catalogo=cat, tarifario=tarifario
        )
        fila = res["costos_por_broker"][0]
        assert fila["procedencia"] == "tarifario" and fila["fecha_tarifa"] == "2026-12-19"
        assert fila["procedencia_texto"] == "Tarifario de BRK_X al 19/12/2026"
        propias = [_fila("comision_pct", "0.40", "2026-03-01", clave="desde")]
        res = _comparar(
            _items(SPY=400_000, QQQ=0, LT03=0, XB01=0, LIQUIDEZ=600_000),
            ["BRK_X"],
            catalogo=cat,
            propias=propias,
            tarifario=tarifario,
        )
        assert res["costos_por_broker"][0]["procedencia"] == "propia"
        sin_fecha = _comparar(_items(), ["BRK_A"])["costos_por_broker"][0]
        assert sin_fecha["procedencia"] == "catalogo" and sin_fecha["fecha_tarifa"] is None

    def test_tarifas_mixtas_se_dicen_mixtas(self):
        cat = _catalogo()
        propias = [_fila("comision_pct", "0.30", "2026-03-01", broker="BRK_A", clase="cedear", clave="desde")]
        fila = _comparar(_items(), ["BRK_A"], catalogo=cat, propias=propias)["costos_por_broker"][0]
        assert fila["procedencia"] == "mixta" and fila["fecha_tarifa"] == "2026-03-01"


class TestTramosPorVolumen:
    TRAMOS = [
        {"desde": 0, "comision_pct": "0.60"},
        {"desde": 5_000_000, "comision_pct": "0.40"},
        {"desde": 10_000_000, "comision_pct": "0.25"},
    ]

    def _cat_t(self):
        cat = _catalogo()
        cat["brokers"]["BRK_T"] = {
            "nombre": "BRK_T",
            "planes": {"estandar": {"cedear": _com(None, None, der=False, iva=False)}},
        }
        return cat

    def _res(self, tramos):
        fila = [_fila("comision_tramos", tramos, "2026-12-19", broker="BRK_T")]
        items = [
            {"ticker": "SPY", "lado": "compra", "monto": "6000000.00"},
            {"ticker": "LIQUIDEZ", "lado": "compra", "monto": "6000000.00"},
        ]
        return _comparar(items, ["BRK_A", "BRK_T"], 12_000_000, catalogo=self._cat_t(), tarifario=fila)

    def test_c4_se_usa_el_tramo_de_menor_volumen_no_el_del_aporte(self):
        res = self._res(self.TRAMOS)
        assert _totales(res)["BRK_T"] == "47190.00"  # 36.000 + 3.000 + 8.190; NO 21.780 (tramo del aporte)
        assert _totales(res)["BRK_A"] == "39930.00" and res["broker_elegido"] == "BRK_A"

    def test_c4_el_orden_en_que_llegan_los_tramos_no_importa(self):
        assert _totales(self._res(list(reversed(self.TRAMOS)))) == _totales(self._res(self.TRAMOS))

    def test_c4_sin_desde_no_se_adivina(self):
        sin_desde = [{"comision_pct": "0.60"}, {"comision_pct": "0.25"}]
        res = self._res(sin_desde)
        assert _totales(res)["BRK_T"] is None
        assert "no dicen desde qué volumen" in res["costos_por_broker"][1]["motivo_sd"]
        assert res["broker_elegido"] == "BRK_A"

    def test_c4_un_solo_tramo_sin_desde_vale(self):
        assert tramo_menor_volumen([{"comision_pct": "0.60"}]).comision_pct == Decimal("0.60")

    def test_c4_tramos_no_decrecientes_se_usan_y_se_avisan(self):
        crecientes = [{"desde": 0, "comision_pct": "0.30"}, {"desde": 1_000_000, "comision_pct": "0.60"}]
        elegido = tramo_menor_volumen(crecientes)
        assert elegido.comision_pct == Decimal("0.30") and elegido.aviso == "tramos_no_decrecientes"
        assert tramo_menor_volumen(self.TRAMOS).aviso is None
        assert tramo_menor_volumen([]).comision_pct is None and tramo_menor_volumen(None).comision_pct is None

    def test_tramos_en_el_catalogo_base(self):
        cat = self._cat_t()
        cat["brokers"]["BRK_T"]["planes"]["estandar"]["cedear"]["comision_tramos"] = self.TRAMOS
        arancel, procs, _ = _arancel_efectivo(cat, "BRK_T", "estandar", "cedear", [])
        assert arancel["comision_pct"] == Decimal("0.60") and arancel["tramos_aviso"] is None
        assert procs["comision_pct"].metodo == "directo"  # es del catálogo, no de una capa


# --------------------------------------------------------------------------------------------------------------------
# broker_mas_barato determinista (OG-3) y compras con varios brokers
# --------------------------------------------------------------------------------------------------------------------


class TestDesempateYCompras:
    def test_og3_broker_mas_barato_no_depende_del_orden_de_la_lista(self):
        cat = _catalogo()
        cat["brokers"]["BRK_D"] = copy.deepcopy(cat["brokers"]["BRK_A"])
        for orden in (["BRK_A", "BRK_D"], ["BRK_D", "BRK_A"]):
            assert broker_mas_barato(400_000, orden, {}, "cedear", "compra", cat)[0] == "BRK_A"
            assert broker_mas_barato(400_000, orden, {}, "cedear", "compra", cat, principal="BRK_D")[0] == "BRK_D"

    def _filas(self):
        return [
            {"ticker": "SPY", "clase": "mercado_amplio", "peso": 40.0},
            {"ticker": "QQQ", "clase": "tecnologia_ia", "peso": 10.0},
            {"ticker": "LT03", "clase": "pesos", "peso": 20.0},
            {"ticker": "XB01", "clase": "bonos_usd", "peso": 10.0},
            {"ticker": "LIQUIDEZ", "clase": "liquidez", "peso": 20.0},
        ]

    def _compras(self, brokers, **extra):
        precios = {"SPY": 100, "QQQ": 100, "LT03": 100, "XB01": 100}
        return compras_multibroker(
            "aislado",
            self._filas(),
            "1000000",
            precios,
            brokers=brokers,
            principal=extra.pop("principal", None),
            catalogo_costos=extra.pop("catalogo", _catalogo()),
            **extra,
        )

    def test_la_lista_de_compras_es_una_y_la_del_elegido(self):
        res = self._compras(["BRK_A", "BRK_B", "BRK_S"])
        assert res["broker_elegido"] == "BRK_A"
        assert _totales(res) == {"BRK_A": "4431.02", "BRK_B": "5929.00", "BRK_S": None}
        compras = {c["ticker"]: c["monto"] for c in res["compras"]["compras"]}
        assert compras["SPY"] == "400000.00" and compras["QQQ"] == "100000.00"
        # el costo del elegido sale de la liquidez: 200.000 − 4.431,02
        assert res["compras"]["costo_total"] == "4431.02" and compras["LIQUIDEZ"] == "195568.98"

    def test_sin_ningun_broker_con_dato_no_se_descuenta_nada_y_el_costo_es_sd(self):
        res = self._compras(["BRK_S"])
        assert res["broker_elegido"] is None
        assert res["compras"]["costo_total"] is None
        assert {c["ticker"]: c["monto"] for c in res["compras"]["compras"]}["LIQUIDEZ"] == "200000.00"

    def test_vacio_equivale_a_todos(self):
        assert self._compras([]) == self._compras(["BRK_S", "BRK_C", "BRK_B", "BRK_A"])

    def test_la_lista_final_usa_las_tarifas_propias(self):
        propias = [_fila("comision_pct", "0.10", "2026-03-01", broker="BRK_A", clase="cedear", clave="desde")]
        res = self._compras(["BRK_A", "BRK_B"], comisiones_propias=propias)
        assert _totales(res)["BRK_A"] == "2011.02"  # SPY 726,00 + QQQ 181,50 con la comisión propia de 0,10 %
        assert res["costos_por_broker"][0]["procedencia"] == "mixta"


# --------------------------------------------------------------------------------------------------------------------
# La aprobación recalcula con la misma entrada y guarda el broker elegido (integración con el paquete de G23)
# --------------------------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def planes():
    return _armar_planes_contexto(g.construir_paquete(), g.PERFIL, g.BONOS, g.LETRAS, None)


def _ctx(planes, **comisiones):
    cat = _catalogo()
    return {
        "perfil": g.PERFIL,
        "bonos_disponibles": g.BONOS,
        "letras_disponibles": g.LETRAS,
        "tendencias": None,
        "planes": planes,
        "precios": dict(g.PRECIOS),
        "lotes": {},
        "comisiones": {"catalogo": cat, "propias": [], "principal": None, "planes": {}, **comisiones},
        "tenencias_valuadas": {"items": []},
    }


class TestAprobacion:
    def test_brokers_de_acepta_lista_vacia_ausente_y_el_broker_viejo(self):
        assert brokers_de({}) == [] and brokers_de({"brokers": []}) == []
        assert brokers_de({"brokers": ["A", "B"]}) == ["A", "B"] and brokers_de({"broker": "A"}) == ["A"]
        assert brokers_de({"brokers": "A"}) == ["A"] and brokers_de({"brokers": None, "broker": None}) == []

    def test_la_ganancia_del_plan_moderado_3_es_la_de_lo_que_se_compra(self, planes):
        _, oficial = evaluar_y_comparar_aprobacion(
            _ctx(planes), (), {"aporte_ars": "1000000", "horizonte": "moderado_3", "brokers": []}, {}
        )
        gan = oficial["ganancia"]
        assert gan["estado"] == "ok" and gan["plazo_meses"] == 3 and gan["base_de_pesos"] == "compra"
        # con unidades enteras la compra se parece al objetivo pero no es el objetivo: el titular sale de la compra
        pesos_compra = oficial["pesos_de_compra"]
        assert sum(pesos_compra) == pytest.approx(100.0)
        assert gan["ganancia_ars"] == pytest.approx(5700, abs=60)
        esperado_compra = sum(
            w / 100 * m for w, m in zip(pesos_compra, planes["moderado_3"]["real"]["por_clase"], strict=True)
        )
        assert gan["ganancia_ars"] == round(1_000_000 * esperado_compra)
        assert gan["fuente_inflacion"] and "REM" in gan["fuente_inflacion"]
        assert gan["nominal"]["ganancia_ars"] is not None and gan["rango"]["estimado"] is False

    def test_og1_con_rebalanceo_la_ganancia_sigue_a_la_compra_y_no_al_objetivo(self, planes):
        ctx = _ctx(planes)
        entrada = {"aporte_ars": "1000000", "horizonte": "moderado_3", "brokers": []}
        _, aislado = evaluar_y_comparar_aprobacion(ctx, (), entrada, {})
        # tenencias que ya superan el objetivo de todo menos liquidez: el aporte entero va a liquidez
        tenencias = [
            {"ticker": f["ticker"], "cantidad": "1000", "valor_ars": "10000000"}
            for f in aislado["filas"]
            if f["ticker"] != "LIQUIDEZ"
        ]
        _, rebal = evaluar_y_comparar_aprobacion(
            ctx, (), {**entrada, "modo": "rebalanceo_compra", "tenencias": tenencias}, {}
        )
        assert rebal["pesos_por_clase"] == aislado["pesos_por_clase"]  # el objetivo es el mismo...
        assert rebal["pesos_de_compra"][I["liquidez"]] == 100.0  # ...pero lo que se compra es otra cosa
        assert (
            rebal["ganancia"]["ganancia_ars"] == 3000
        )  # 1.000.000 × 0,0030 de la liquidez, y no los 5.700 del objetivo
        assert rebal["ganancia"]["ganancia_ars"] != aislado["ganancia"]["ganancia_ars"]

    def test_rebalanceo_con_ventas_la_ganancia_es_sd(self, planes):
        ctx = _ctx(planes)
        entrada = {"aporte_ars": "1000000", "horizonte": "moderado_3"}
        _, aislado = evaluar_y_comparar_aprobacion(ctx, (), entrada, {})
        tenencias = [
            {"ticker": f["ticker"], "cantidad": "100000", "valor_ars": "50000000"}
            for f in aislado["filas"]
            if f["ticker"] != "LIQUIDEZ"
        ]
        _, rebal = evaluar_y_comparar_aprobacion(
            ctx, (), {**entrada, "modo": "rebalanceo_compra_venta", "tenencias": tenencias}, {}
        )
        if any(c["lado"] == "venta" for c in rebal["compras"]["compras"]):
            assert rebal["ganancia"]["estado"] == "sd" and rebal["ganancia"]["motivo"] == "rebalanceo_con_ventas"

    def test_sin_plan_o_sin_aporte_la_ganancia_es_sd(self, planes):
        _, sin_aporte = evaluar_y_comparar_aprobacion(
            _ctx(planes), (), {"aporte_ars": "0", "horizonte": "moderado_3"}, {}
        )
        assert sin_aporte["ganancia"]["motivo"] == "sin_aporte"
        _, sin_plan = evaluar_y_comparar_aprobacion(_ctx({}), (), {"aporte_ars": "1000", "horizonte": "moderado_3"}, {})
        assert sin_plan["ganancia"]["estado"] == "sd"

    def test_el_broker_elegido_queda_en_el_resultado_y_el_cliente_tiene_que_coincidir(self, planes):
        ctx = _ctx(planes, principal="BRK_B")
        entrada = {"aporte_ars": "1000000", "horizonte": "moderado_6", "brokers": ["BRK_B", "BRK_A", "BRK_S"]}
        coincide, oficial = evaluar_y_comparar_aprobacion(ctx, (), entrada, {})
        assert oficial["broker_elegido"] == "BRK_A" and oficial["brokers"] == ["BRK_A", "BRK_B", "BRK_S"]
        assert oficial["brokers_sin_dato"] == ["BRK_S"] and oficial["brokers_modo"] == "conviene"
        assert oficial["contra_principal"]["estado"] == "mas_caro"
        assert [c["broker"] for c in oficial["costos_por_broker"]] == ["BRK_A", "BRK_B", "BRK_S"]
        base = {"compras": oficial["compras"]["compras"], "liquidez": oficial["compras"]["liquidez"]}
        assert evaluar_y_comparar_aprobacion(ctx, (), entrada, {**base, "broker_elegido": "BRK_A"})[0] is True
        assert evaluar_y_comparar_aprobacion(ctx, (), entrada, {**base, "broker_elegido": "BRK_B"})[0] is False
        gan = oficial["ganancia"]["ganancia_ars"]
        assert evaluar_y_comparar_aprobacion(ctx, (), entrada, {**base, "ganancia_ars": gan + 1})[0] is True
        assert evaluar_y_comparar_aprobacion(ctx, (), entrada, {**base, "ganancia_ars": gan + 2})[0] is False
        assert isinstance(coincide, bool)

    def test_el_orden_de_los_brokers_en_la_entrada_no_cambia_el_resultado(self, planes):
        ctx = _ctx(planes)
        resultados = []
        for brokers in (["BRK_A", "BRK_B"], ["BRK_B", "BRK_A"], []):
            _, oficial = evaluar_y_comparar_aprobacion(
                ctx, (), {"aporte_ars": "1000000", "horizonte": "moderado_6", "brokers": brokers}, {}
            )
            resultados.append(oficial["broker_elegido"])
        assert resultados == ["BRK_A", "BRK_A", "BRK_A"]
