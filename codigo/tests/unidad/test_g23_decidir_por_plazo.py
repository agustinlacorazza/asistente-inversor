"""G23: «Decidir hoy» según el plazo. Casos del Economista (`g23_casos_economista.md`): EJEMPLO INVENTADO.

Cubre los casos 1 a 4: paquete sintético con cinco claves, piso sin cumplir, `largo` contra «Planes» e invariantes
I1 a I9 y I13 como propiedades. Sin red, sin IA y sin datos de la persona.
"""

from __future__ import annotations

import json
import random

import pytest
from inversor.aplicacion.aprobacion_decision import HorizonteInvalido, evaluar_y_comparar_aprobacion
from inversor.aplicacion.contexto_decision import _armar_planes_contexto
from inversor.dominio.cartera.asignacion import construir
from inversor.dominio.cartera.decision_plazo import filas_desde_plan
from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import calcular, evaluar, pesos_por_clase
from inversor.dominio.planes.decision import (
    CLAVES_DECISION,
    SIN_CAUCION,
    SIN_PLAN,
    controles_de_riesgo,
    reparto_de_decision,
)
from inversor.dominio.riesgo.escenarios import CLASES

from tests.datos_sinteticos import paquete_g23 as g

PLAZOS_CORTOS = ("moderado_3", "moderado_6", "alto_3", "alto_6")
CINCO = tuple(CLAVES_DECISION)
I = {c: k for k, c in enumerate(CLASES)}  # noqa: E741


def _planes(paquete, tendencias=None):
    return _armar_planes_contexto(paquete, g.PERFIL, g.BONOS, g.LETRAS, tendencias)


def _expandir(clases):
    return [float(clases.get(c, 0)) for c in CLASES]


def _filas(planes, clave, ajustes=None):
    return filas_desde_plan({**planes[clave], "clave": clave}, g.PERFIL, ajustes)


def _por_ticker(filas):
    return {f["ticker"]: f["peso"] for f in filas}


def _ctx(planes):
    return {
        "perfil": g.PERFIL,
        "bonos_disponibles": g.BONOS,
        "letras_disponibles": g.LETRAS,
        "tendencias": None,
        "planes": planes,
        "precios": {k: v for k, v in g.PRECIOS.items()},
        "lotes": {},
        "comisiones": {"catalogo": None, "propias": []},
        "tenencias_valuadas": {"items": []},
    }


@pytest.fixture(scope="module")
def paquete():
    return g.construir_paquete()


@pytest.fixture(scope="module")
def planes(paquete):
    return _planes(paquete)


# --------------------------------------------------------------------------------------------------------------------
# Caso 1: paquete sintético con cinco claves distintas
# --------------------------------------------------------------------------------------------------------------------


class TestCaso1CincoClaves:
    def test_el_contexto_trae_las_cinco_claves_reales(self, planes):
        assert tuple(planes) == CINCO

    @pytest.mark.parametrize("clave", CINCO)
    def test_pesos_clase_es_el_de_la_tabla_1_3_y_esta_justificado(self, planes, clave):
        e = planes[clave]
        assert e["pesos_clase"] == pytest.approx(g.REPARTOS[clave], abs=0.01)
        assert e["justificado"] is True
        assert e["motivo"] == ""
        assert sum(e["pesos_clase"]) == pytest.approx(100, abs=0.01)

    @pytest.mark.parametrize("clave", PLAZOS_CORTOS)
    def test_pesos_clase_sale_de_calcular_con_el_mismo_p_max_que_planes(self, paquete, planes, clave):
        nombre, h = g.PLANES_CLAVES[clave]
        plan = calcular(paquete, nombre, int(h), g.MONTO)
        assert plan["estado"] == "ok"
        assert planes[clave]["pesos_clase"] == pytest.approx(_expandir(plan["clases"]), abs=0.01)

    def test_largo_es_el_calculo_de_planes_a_12_meses(self, paquete, planes):
        plan = calcular(paquete, "largo", 12, g.MONTO)
        assert planes["largo"]["pesos_clase"] == pytest.approx(_expandir(plan["clases"]), abs=0.01)

    def test_cada_clave_usa_la_matriz_de_su_plazo(self, planes):
        meses = {c: planes[c]["meses"] for c in CINCO}
        assert meses == {"largo": 12, "moderado_3": 3, "moderado_6": 6, "alto_3": 3, "alto_6": 6}
        for clave, (_, h) in g.PLANES_CLAVES.items():
            assert planes[clave]["escenarios"]["R"] == g.matriz(h, g.MU[h])["R"]

    # métricas de la tabla 1.3: (esperado, p10, p90, cvar, prob_perdida, piso, tope)
    METRICAS = {
        "largo": (0.0381, -0.0477, 0.0810, 0.2193, 0.20, 0.0120, None),
        "moderado_3": (0.0057, -0.0130, 0.01505, 0.0504, 0.20, 0.0030, 0.052),
        "moderado_6": (0.01535, -0.0313, 0.038675, 0.1246, 0.20, 0.0060, 0.126),
        "alto_3": (0.0069, -0.0273, 0.0240, 0.0957, 0.20, 0.0030, 0.096),
        "alto_6": (0.0187, -0.07265, 0.064375, 0.25535, 0.20, 0.0060, 0.256),
    }

    @pytest.mark.parametrize("clave", CINCO)
    def test_metricas_reales_de_la_tabla_1_3(self, planes, clave):
        esperado, p10, p90, cvar, prob, piso, tope = self.METRICAS[clave]
        e = planes[clave]
        m = evaluar(e["escenarios"], e["pesos_clase"], 0.95)
        assert m["esperado"] == pytest.approx(esperado, abs=1e-9)
        assert m["p10"] == pytest.approx(p10, abs=1e-9)
        assert m["p90"] == pytest.approx(p90, abs=1e-9)
        assert m["cvar"] == pytest.approx(cvar, abs=1e-9)
        assert m["prob_perdida"] == pytest.approx(prob, abs=1e-9)
        assert e["piso"] == pytest.approx(piso, abs=1e-12)
        assert e["tope"] == (pytest.approx(tope) if tope is not None else None)

    def test_en_pesos_reales_de_hoy_no_mezcla_nominal_con_real(self, planes):
        e = planes["moderado_3"]
        esperado = evaluar(e["escenarios"], e["pesos_clase"], 0.95)["esperado"]
        assert esperado * g.MONTO == pytest.approx(5_700, abs=1e-6)  # y no 67.257 (el nominal)
        assert e["real"]["en_pesos_reales"] is True
        nominal = (1 + esperado) * (1 + g.inflacion("3")) - 1
        assert nominal == pytest.approx(0.067257, abs=1e-6)

    @pytest.mark.parametrize("clave", CINCO)
    def test_i14_cada_clave_viaja_con_su_procedencia(self, planes, clave):
        procedencia = planes[clave]["procedencia"]
        assert procedencia["plazo_meses"] == planes[clave]["meses"]
        assert procedencia["fecha_paquete"] == "2026-12-18"
        assert procedencia["fuente_inflacion"].startswith("REM del BCRA")
        assert planes[clave]["mundo"] == "pesos_reales"

    def test_i14_sin_fuente_es_s_d_y_no_un_valor_inventado(self):
        paquete = g.construir_paquete()
        for macro in paquete["macro"].values():
            del macro["fuente"]
        assert _planes(paquete)["moderado_3"]["procedencia"]["fuente_inflacion"] is None

    def test_moderado_3_usa_la_matriz_de_3_meses_y_no_la_de_6(self, planes):
        e3 = evaluar(planes["moderado_3"]["escenarios"], planes["moderado_3"]["pesos_clase"], 0.95)["esperado"]
        con_6 = evaluar(planes["moderado_6"]["escenarios"], planes["moderado_3"]["pesos_clase"], 0.95)["esperado"]
        assert e3 == pytest.approx(0.0057, abs=1e-9)
        assert con_6 != pytest.approx(e3, abs=1e-4)

    def test_los_instrumentos_son_los_del_plazo_no_los_del_perfil(self, planes):
        dentro = {c: planes[c]["dentro_de_clase"] for c in CINCO}
        assert set(dentro["moderado_3"]["bonos_usd"]) == {"XB01", "XB02"}
        assert set(dentro["alto_6"]["bonos_usd"]) == {"XB01", "XB03"}
        assert set(dentro["largo"]["bonos_usd"]) == {"XB01", "XB04"}
        assert set(dentro["moderado_3"]["pesos"]) == {"LT03"}
        assert set(dentro["moderado_6"]["pesos"]) == {"LT06"}
        assert set(dentro["largo"]["pesos"]) == {"LT07"}
        assert {"cripto", "acciones_ar"} <= set(dentro["alto_6"])

    # tabla 1.5: peso en % de cada instrumento (modo aislado, sin tenencias, sin ajustes)
    COMPRAS = {
        "moderado_3": {
            "SPY": 60 / 7,
            "VEA": 45 / 7,
            "QQQ": 5,
            "GLD": 5,
            "XB01": 5,
            "XB02": 5,
            "LT03": 20,
            "LIQUIDEZ": 45,
        },
        "moderado_6": {
            "SPY": 100 / 7,
            "VEA": 75 / 7,
            "QQQ": 10,
            "GLD": 5,
            "XB01": 10,
            "XB03": 10,
            "LT06": 15,
            "LIQUIDEZ": 25,
        },
        "alto_3": {
            "SPY": 80 / 7,
            "VEA": 60 / 7,
            "QQQ": 10,
            "XLE": 5,
            "GLD": 5,
            "ACC_AR_1": 1.25,
            "ACC_AR_2": 1.25,
            "ACC_AR_3": 1.25,
            "ACC_AR_4": 1.25,
            "XB01": 5,
            "XB02": 5,
            "LT03": 15,
            "LIQUIDEZ": 30,
        },
        "alto_6": {
            "SPY": 120 / 7,
            "VEA": 90 / 7,
            "QQQ": 15,
            "XLE": 10,
            "GLD": 5,
            "IBIT": 5,
            "ACC_AR_1": 2.5,
            "ACC_AR_2": 2.5,
            "ACC_AR_3": 2.5,
            "ACC_AR_4": 2.5,
            "XB01": 5,
            "XB03": 5,
            "LT06": 5,
            "LIQUIDEZ": 10,
        },
        "largo": {
            "SPY": 20,
            "VEA": 15,
            "QQQ": 10,
            "XLE": 5,
            "GLD": 5,
            "XB01": 15,
            "XB04": 15,
            "LT07": 5,
            "LIQUIDEZ": 10,
        },
    }

    @pytest.mark.parametrize("clave", PLAZOS_CORTOS)
    def test_que_compra_decidir_hoy_por_instrumento_tabla_1_5(self, planes, clave):
        filas, recortes, _ = _filas(planes, clave)
        assert recortes == []
        esperado = self.COMPRAS[clave]
        assert _por_ticker(filas) == pytest.approx(esperado, abs=1e-9)
        assert sum(f["peso"] for f in filas) == pytest.approx(100, abs=1e-9)

    def test_la_liquidez_de_moderado_3_es_45_y_la_letra_20_no_50_y_15(self, planes):
        por = _por_ticker(_filas(planes, "moderado_3")[0])
        assert por["LIQUIDEZ"] == pytest.approx(45, abs=1e-9)
        assert por["LT03"] == pytest.approx(20, abs=1e-9)

    def test_alto_6_compra_cripto_y_acciones_argentinas_y_no_las_manda_a_liquidez(self, planes):
        por = _por_ticker(_filas(planes, "alto_6")[0])
        assert por["IBIT"] == pytest.approx(5)
        assert sum(v for k, v in por.items() if k.startswith("ACC_AR_")) == pytest.approx(10)
        assert por["LIQUIDEZ"] == pytest.approx(10)

    def test_las_compras_de_3_y_6_meses_difieren(self, planes):
        def por_clase(clave):
            return pesos_por_clase(_filas(planes, clave)[0])

        for riesgo in ("moderado", "alto"):
            a, b = por_clase(f"{riesgo}_3"), por_clase(f"{riesgo}_6")
            assert sum(abs(x - y) for x, y in zip(a, b, strict=True)) >= 10
        todas = {tuple(round(x, 4) for x in pesos_por_clase(_filas(planes, c)[0])) for c in CINCO}
        assert len(todas) == 5

    @pytest.mark.parametrize("clave", PLAZOS_CORTOS)
    def test_no_se_compra_el_bono_ni_la_letra_del_perfil_en_un_plan_de_plazo(self, planes, clave):
        tickers = set(_por_ticker(_filas(planes, clave)[0]))
        assert "XB04" not in tickers
        assert "LT07" not in tickers

    @pytest.mark.parametrize("clave", PLAZOS_CORTOS)
    def test_i13_lo_repartido_iguala_pesos_clase_y_la_liquidez_no_se_pierde(self, planes, clave):
        filas, _, _ = _filas(planes, clave)
        assert pesos_por_clase(filas) == pytest.approx(planes[clave]["pesos_clase"], abs=0.01)

    def test_la_aprobacion_recalcula_con_la_misma_clave(self, planes):
        ctx = _ctx(planes)
        vistos = {}
        for clave in CINCO:
            _, oficial = evaluar_y_comparar_aprobacion(
                ctx, (), {"aporte_ars": "1000000", "horizonte": clave, "modo": "aislado", "ajustes": []}, {}
            )
            assert oficial["horizonte"] == clave
            assert oficial["pesos_por_clase"] == pytest.approx(g.REPARTOS[clave], abs=0.01)
            vistos[clave] = [(c["ticker"], c["cantidad"]) for c in oficial["compras"]["compras"]]
        assert vistos["moderado_3"] != vistos["moderado_6"]
        assert vistos["alto_3"] != vistos["alto_6"]
        assert len({json.dumps(v) for v in vistos.values()}) == 5

    def test_la_aprobacion_mide_el_riesgo_con_la_matriz_de_la_clave(self, planes):
        ctx = _ctx(planes)
        _, oficial = evaluar_y_comparar_aprobacion(ctx, (), {"aporte_ars": "1000000", "horizonte": "moderado_3"}, {})
        assert oficial["riesgo"]["esperado"] == pytest.approx(0.0057, abs=1e-9)  # y no 0,01535 (la de "6")
        assert oficial["infracciones"] == []

    @pytest.mark.parametrize("clave", ["moderado", "alto", "alto_12", "", "otro"])
    def test_una_clave_que_no_existe_no_se_recalcula_con_otra(self, planes, clave):
        entrada = {"aporte_ars": "1000", "horizonte": clave or "otro"}
        with pytest.raises(HorizonteInvalido):
            evaluar_y_comparar_aprobacion(_ctx(planes), (), entrada, {})

    def test_variante_1_6_la_chance_maxima_de_perder_empuja_a_liquidez_pero_no_bajo_el_piso(self):
        paquete = g.construir_paquete(
            prob_max_pct={"moderado": {"3": 15, "6": 30, "12": 25}, "alto": g.PROB_MAX_PCT["alto"]}
        )
        e = _planes(paquete)["moderado_3"]
        assert e["pesos_clase"] == [0, 0, 0, 0, 0, 0, 0, 0, 0, 100]
        assert e["justificado"] is True
        m = evaluar(e["escenarios"], e["pesos_clase"], 0.95)
        assert m["esperado"] == pytest.approx(0.0030, abs=1e-9)
        assert e["pesos_clase"] == pytest.approx(_expandir(calcular(paquete, "moderado", 3, g.MONTO)["clases"]))


# --------------------------------------------------------------------------------------------------------------------
# Caso 2: el piso de rendimiento no se cumple
# --------------------------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def paquete_negativo():
    return g.construir_paquete(g.mu_negativo_3m())


@pytest.fixture(scope="module")
def planes_negativo(paquete_negativo):
    return _planes(paquete_negativo)


class TestCaso2PisoSinCumplir:
    def test_reparto_de_refugio_con_numeros(self, planes_negativo):
        e = planes_negativo["moderado_3"]
        assert e["pesos_clase"] == [0, 0, 0, 0, 0, 0, 0, 20, 0, 80]
        assert e["justificado"] is False
        assert e["origen"] == "refugio"
        assert "hoy no hay una inversión que lo justifique" in e["motivo"]
        assert e["piso"] == 0

    def test_planes_no_compra_nada_y_decidir_hoy_propone_refugio(self, paquete_negativo):
        assert calcular(paquete_negativo, "moderado", 3, g.MONTO)["estado"] == "sin_plan"

    def test_que_compra_con_un_millon(self, planes_negativo):
        filas, _, _ = _filas(planes_negativo, "moderado_3")
        assert _por_ticker(filas) == pytest.approx({"LT03": 20, "LIQUIDEZ": 80})
        assert not {f["clase"] for f in filas} & {"mercado_amplio", "tecnologia_ia", "energia", "refugio", "bonos_usd"}

    def test_metricas_del_refugio_con_signo(self, planes_negativo):
        e = planes_negativo["moderado_3"]
        m = evaluar(e["escenarios"], e["pesos_clase"], 0.95)
        assert m["esperado"] == pytest.approx(-0.0026, abs=1e-9)
        assert m["cvar"] == pytest.approx(0.0098, abs=1e-9)
        assert m["p10"] == pytest.approx(-0.0050, abs=1e-9)
        assert m["p90"] == pytest.approx(-0.0014, abs=1e-9)
        assert m["prob_perdida"] == pytest.approx(1.0)

    def test_las_claves_de_otros_plazos_siguen_justificadas_y_alto_3_comparte_el_mundo_de_3_meses(
        self, planes_negativo
    ):
        assert planes_negativo["alto_3"]["justificado"] is False
        assert all(planes_negativo[c]["justificado"] for c in ("largo", "moderado_6", "alto_6"))

    def test_2b_sin_letra_para_el_plazo_todo_en_liquidez(self):
        e = _planes(g.construir_paquete(g.mu_negativo_3m(), sin_pesos=True))["moderado_3"]
        assert e["pesos_clase"] == [0] * 9 + [100]
        assert e["justificado"] is False

    def test_2c_si_pesos_rinde_peor_que_liquidez_no_se_compra_letra_porque_si(self):
        mu = g.mu_negativo_3m()
        mu["3"][I["pesos"]] = -0.0050
        e = _planes(g.construir_paquete(mu))["moderado_3"]
        assert e["pesos_clase"] == [0] * 9 + [100]
        assert e["justificado"] is False

    def test_2d_si_la_liquidez_rinde_bien_el_refugio_es_el_plan_elegido(self):
        mu = g.mu_negativo_3m()
        mu["3"][I["liquidez"]] = 0.0030
        e = _planes(g.construir_paquete(mu))["moderado_3"]
        assert e["pesos_clase"] == [0] * 9 + [100]
        assert e["justificado"] is True
        assert e["motivo"] == ""

    def test_2e_sin_tasa_de_caucion_no_se_propone_ni_se_inventa_una(self):
        e = _planes(g.construir_paquete(sin_liquidez=True))["moderado_3"]
        assert e["pesos_clase"] is None
        assert e["justificado"] is False
        assert e["motivo"] == SIN_CAUCION
        filas, _, _ = _filas({"moderado_3": e}, "moderado_3")
        assert _por_ticker(filas) == {"LIQUIDEZ": 100}

    def test_2f_paquete_que_no_esta_ok_no_cae_a_la_estrategia(self):
        assert _planes({"estado": "sin_plan", "motivo": "sin datos"}) == {}
        _, oficial = evaluar_y_comparar_aprobacion(_ctx({}), (), {"aporte_ars": "1000", "horizonte": "moderado_3"}, {})
        assert oficial["justificado"] is False
        assert oficial["motivo_plan"] == SIN_PLAN
        assert oficial["pesos_por_clase"] == [0] * 9 + [100]
        assert [c["ticker"] for c in oficial["compras"]["compras"]] == ["LIQUIDEZ"]

    def test_un_ajuste_de_ia_no_rescata_renta_variable_en_un_plan_no_justificado(self, planes_negativo):
        ajustes = [{"objetivo": "mercado_amplio", "delta_pp": 10.0, "motivo": "IA", "grupo": ""}]
        filas, recortes, detalle = _filas(planes_negativo, "moderado_3", ajustes)
        assert _por_ticker(filas) == pytest.approx({"LT03": 20, "LIQUIDEZ": 80})
        assert detalle[0]["tipo"] == "plan_no_justificado"
        assert recortes


# --------------------------------------------------------------------------------------------------------------------
# Caso 3: «largo» sigue la asignación estratégica y coincide con «Planes» a 12 meses
# --------------------------------------------------------------------------------------------------------------------


class TestCaso3Largo:
    def test_decidir_hoy_y_planes_dan_el_mismo_reparto(self, paquete, planes):
        filas, _ = construir(g.PERFIL, g.BONOS, g.LETRAS)
        assert pesos_por_clase(filas) == pytest.approx(g.REPARTOS["largo"], abs=0.01)
        assert paquete["largo"] == g.REPARTOS["largo"]
        assert planes["largo"]["pesos_clase"] == pytest.approx(g.REPARTOS["largo"], abs=0.01)
        assert planes["largo"]["alineado_con_planes"] is True
        assert planes["largo"]["diferencia_pp"] == pytest.approx(0, abs=0.01)

    def test_con_tendencia_que_planes_no_uso_la_diferencia_se_ve_y_se_mide(self, paquete):
        tendencias = {"SPY": True, "VEA": False, "QQQ": True, "XLE": True, "GLD": True}
        e = _planes(paquete, tendencias)["largo"]
        assert e["alineado_con_planes"] is False
        assert e["diferencia_pp"] == pytest.approx(7.5)
        filas, _ = construir(g.PERFIL, g.BONOS, g.LETRAS, tendencias=tendencias)
        assert pesos_por_clase(filas) == pytest.approx([27.5, 10, 5, 5, 0, 0, 30, 5, 0, 17.5])

    def test_largo_que_espera_menos_que_la_liquidez_se_rotula_y_no_se_reemplaza(self):
        mu12 = list(g.MU["12"])
        for clase, valor in {"mercado_amplio": 0, "tecnologia_ia": 0, "energia": 0, "refugio": 0}.items():
            mu12[I[clase]] = valor
        mu12[I["bonos_usd"]], mu12[I["pesos"]], mu12[I["liquidez"]] = -0.02, -0.01, 0.012
        e = _planes(g.construir_paquete({"12": mu12}))["largo"]
        assert e["pesos_clase"] == g.REPARTOS["largo"]  # el reparto de la persona, intacto
        assert e["justificado"] is False
        assert "largo plazo" in e["motivo"]
        assert e["piso"] == pytest.approx(0.012)
        esperado = evaluar(e["escenarios"], e["pesos_clase"], 0.95)["esperado"]
        assert esperado == pytest.approx(-0.0053, abs=1e-9)

    def test_largo_con_dos_decimales_de_diferencia_sigue_alineado(self, paquete):
        largo = [35.004, 10, 5, 5, 0, 0, 30, 5, 0, 9.996]
        e = _planes(g.construir_paquete(largo=largo))["largo"]
        assert e["alineado_con_planes"] is True

    def test_largo_no_depende_del_riesgo_moderado_o_alto(self, planes):
        # la clave `largo` es una sola: no hay `largo_moderado`
        assert "largo" in planes and not any(c.startswith("largo_") for c in planes)


# --------------------------------------------------------------------------------------------------------------------
# Caso 4: invariantes I1 a I9 como propiedades (semilla fija)
# --------------------------------------------------------------------------------------------------------------------


def _mu_azar(rng):
    """Rendimientos reales esperados al azar (semilla fija) para los tres plazos; cubre justificado y refugio."""
    salida = {}
    for h in g.PLAZOS:
        escala = int(h) / 12
        salida[h] = [round(rng.uniform(-0.05, 0.08) * escala, 5) for _ in CLASES]
    return salida


def _variantes():
    rng = random.Random(20261219)
    yield g.construir_paquete()
    yield g.construir_paquete(g.mu_negativo_3m())
    for _ in range(40):
        yield g.construir_paquete(_mu_azar(rng))


class TestInvariantes:
    def test_i1_a_i9_en_las_cinco_claves(self):
        justificados = refugios = 0
        for paquete in _variantes():
            planes = _planes(paquete)
            for clave in CINCO:
                e = planes[clave]
                w = e["pesos_clase"]
                assert w is not None
                assert sum(w) == pytest.approx(100, abs=0.01)  # I1
                assert all(isinstance(x, float | int) and x == x and abs(x) != float("inf") and x >= 0 for x in w)  # I2
                if clave != "largo":
                    assert pl.cumple(w, e["limites"]) == [], (clave, w)  # I3
                m = evaluar(e["escenarios"], w, 0.95)
                if e["justificado"] and clave != "largo":
                    assert m["esperado"] >= e["piso"] - 1e-9 >= -1e-9  # I4
                    assert m["cvar"] <= e["tope"] + 1e-9  # I5
                    justificados += 1
                if not e["justificado"] and clave != "largo":
                    refugios += 1
                    rv_bonos_dolares = sum(w[I[c]] for c in CLASES if c not in ("pesos", "liquidez"))
                    assert rv_bonos_dolares == 0  # I6
                    assert e["motivo"]
                if clave != "largo":  # I8: lo mismo que «Planes»
                    plan = calcular(paquete, e["plan"], e["meses"], g.MONTO)
                    if plan["estado"] == "ok":
                        assert w == pytest.approx(_expandir(plan["clases"]), abs=0.01)
                    else:
                        assert e["justificado"] is False and plan["clases"] == {}
                # I9: la matriz es la del plazo
                esperada = g.matriz(str(e["meses"]), paquete["esperado_real"][str(e["meses"])])
                assert {k: e["escenarios"][k] for k in ("R", "p")} == {k: esperada[k] for k in ("R", "p")}
        assert justificados and refugios  # las propiedades se ejercitaron con los dos caminos

    def test_i7_determinismo_byte_a_byte(self):
        a, b = _planes(g.construir_paquete()), _planes(g.construir_paquete())
        assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
        fa, fb = _filas(a, "alto_6"), _filas(b, "alto_6")
        assert json.dumps(fa, sort_keys=True) == json.dumps(fb, sort_keys=True)

    def test_i13_el_reparto_por_instrumento_suma_pesos_clase_en_todas_las_variantes(self):
        for paquete in _variantes():
            planes = _planes(paquete)
            for clave in PLAZOS_CORTOS:
                filas, recortes, _ = _filas(planes, clave)
                assert recortes == []
                assert pesos_por_clase(filas) == pytest.approx(planes[clave]["pesos_clase"], abs=0.01)
                assert sum(f["peso"] for f in filas) == pytest.approx(100, abs=1e-9)

    def test_i3_ajustes_de_ia_siempre_dentro_de_los_limites_del_perfil_y_con_liquidez_minima(self, planes):
        rng = random.Random(7)
        objetivos = ["mercado_amplio", "SPY", "QQQ", "bonos_usd", "pesos", "LT06", "XB01", "energia", "INEXISTENTE"]
        for _ in range(200):
            clave = rng.choice(PLAZOS_CORTOS)
            ajustes = [
                {
                    "objetivo": rng.choice(objetivos),
                    "delta_pp": round(rng.uniform(-15, 15), 1),
                    "motivo": "x",
                    "grupo": "",
                }
                for _ in range(rng.randint(0, 4))
            ]
            filas, _, _ = _filas(planes, clave, ajustes)
            assert sum(f["peso"] for f in filas) == pytest.approx(100, abs=1e-6)
            assert all(f["peso"] >= 0 for f in filas)
            liquidez = next(f["peso"] for f in filas if f["ticker"] == "LIQUIDEZ")
            assert liquidez >= g.PERFIL["limites"]["min_liquidez"] - 1e-6
            for f in filas:
                if f["ticker"] != "LIQUIDEZ":
                    assert f["peso"] <= g.PERFIL["limites"]["max_por_instrumento"] + 1e-6
            tesoro = sum(f["peso"] for f in filas if f["clase"] in ("bonos_usd", "pesos") and f["ticker"] != "LIQUIDEZ")
            assert tesoro <= g.PERFIL["limites"]["max_deuda_tesoro_ar"] + 1e-6


class TestAlgoritmoDeCompra:
    """O5: el reparto dentro de cada clase a partir de `pesos_clase` + `dentro_de_clase`."""

    def test_un_ajuste_de_clase_se_reparte_por_q_y_respeta_la_banda(self, planes):
        ajustes = [{"objetivo": "mercado_amplio", "delta_pp": 15.0, "motivo": "IA", "grupo": "g"}]
        filas, recortes, detalle = _filas(planes, "moderado_3", ajustes)
        por = _por_ticker(filas)
        # banda de clase ±10: 15 se recorta a 10, repartido 4/7 y 3/7
        assert por["SPY"] == pytest.approx(60 / 7 + 10 * 4 / 7)
        assert por["VEA"] == pytest.approx(45 / 7 + 10 * 3 / 7)
        assert por["LIQUIDEZ"] == pytest.approx(35)
        assert detalle == [
            {
                "tipo": "banda_clase",
                "objetivo": "mercado_amplio",
                "pedido_pp": 15.0,
                "aplicado_pp": 10.0,
                "limite": 10.0,
                "grupo": "g",
            }
        ]
        assert recortes

    def test_un_ajuste_a_un_instrumento_usa_la_banda_de_instrumento(self, planes):
        filas, _, detalle = _filas(planes, "moderado_6", [{"objetivo": "QQQ", "delta_pp": 8.0, "motivo": "IA"}])
        assert _por_ticker(filas)["QQQ"] == pytest.approx(10 + 5)
        assert detalle[0]["tipo"] == "banda_instrumento" and detalle[0]["aplicado_pp"] == 5.0

    def test_el_tope_por_tema_recorta_y_lo_dice(self, planes):
        # QQQ 15 + 5 = 20 entra en el 20 % por instrumento, pero Tecnología e IA no puede pasar de 15 % por tema
        filas, _, detalle = _filas(planes, "alto_6", [{"objetivo": "QQQ", "delta_pp": 5.0}])
        assert sum(f["peso"] for f in filas if f["clase"] == "tecnologia_ia") == pytest.approx(15)
        assert [d["tipo"] for d in detalle] == ["max_por_tema"]

    def test_el_tope_por_instrumento_recorta_y_lo_dice(self, planes):
        sobre = {**planes["alto_6"], "pesos_clase": [0, 0, 0, 0, 0, 0, 0, 25, 0, 75], "clave": "alto_6"}
        filas, _, detalle = filas_desde_plan(sobre, g.PERFIL)
        assert _por_ticker(filas)["LT06"] == pytest.approx(20)
        assert detalle[0]["tipo"] == "max_por_instrumento"
        assert _por_ticker(filas)["LIQUIDEZ"] == pytest.approx(80)  # lo recortado va a la liquidez, a la vista

    def test_la_deuda_del_tesoro_recorta_primero_la_letra(self, planes):
        filas, _, detalle = _filas(planes, "moderado_6", [{"objetivo": "pesos", "delta_pp": 10.0}])
        por = _por_ticker(filas)
        assert por["XB01"] + por["XB03"] == pytest.approx(20)
        assert por["LT06"] == pytest.approx(15)  # moderado_6 ya está en 35 de Tesoro: no hay margen
        assert detalle[-1]["tipo"] == "max_deuda_tesoro"

    def test_una_clase_sin_instrumento_no_se_pierde_en_silencio(self, planes):
        sin = {**planes["moderado_3"], "dentro_de_clase": {"liquidez": {"LIQUIDEZ": 1.0}}, "clave": "moderado_3"}
        filas, recortes, detalle = filas_desde_plan(sin, g.PERFIL)
        assert _por_ticker(filas) == {"LIQUIDEZ": 100}
        assert {d["tipo"] for d in detalle} == {"sin_instrumento"}
        assert len(recortes) == len(detalle) == 5

    def test_sin_pesos_clase_es_todo_liquidez(self):
        filas, recortes, detalle = filas_desde_plan({"clave": "alto_3", "pesos_clase": None}, g.PERFIL)
        assert _por_ticker(filas) == {"LIQUIDEZ": 100}
        assert recortes == detalle == []

    def test_o6_un_ajuste_de_ia_que_pasa_el_riesgo_aceptado_se_ve_como_infraccion(self, planes):
        ajustes = [{"objetivo": "mercado_amplio", "delta_pp": 10.0, "motivo": "IA", "grupo": ""}]
        entrada = {"aporte_ars": "1000000", "horizonte": "moderado_3", "modo": "aislado", "ajustes": ajustes}
        _, oficial = evaluar_y_comparar_aprobacion(_ctx(planes), (), entrada, {})
        assert [i["clave"] for i in oficial["infracciones"]] == ["cvar"]
        assert oficial["infracciones"][0]["valor"] > planes["moderado_3"]["tope"]
        sin_ajustes = {**entrada, "ajustes": []}
        assert evaluar_y_comparar_aprobacion(_ctx(planes), (), sin_ajustes, {})[1]["infracciones"] == []

    def test_o6_el_piso_se_vuelve_a_controlar_sobre_el_reparto_ajustado(self, planes):
        e = {**planes["moderado_3"], "piso": 0.05}
        assert [i["clave"] for i in controles_de_riesgo(e, 0.0057, 0.0504)] == ["piso"]
        assert controles_de_riesgo({**e, "justificado": False}, 0.0, 9.9) == []  # el refugio no se mide contra un tope
        assert controles_de_riesgo({**e, "clave": "largo"}, 0.0, 9.9) == []

    def test_o8_el_calendario_trae_vencimientos_de_los_instrumentos_del_plan(self):
        paquete = g.construir_paquete()
        paquete["calendario"] = {"3": {"LT03": [{"fecha": "2027-02-20", "texto": "Vence LT03: pasarlo a caución"}]}}
        e = _planes(paquete)
        assert e["moderado_3"]["calendario"] == paquete["calendario"]["3"]
        assert e["moderado_6"]["calendario"] == {}

    def test_reparto_de_decision_con_clave_inexistente_no_existe(self, paquete):
        with pytest.raises(KeyError):
            reparto_de_decision(paquete, "moderado")
