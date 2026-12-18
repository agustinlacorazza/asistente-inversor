"""Auditoría de la lógica (A1–A4): los planes se eligen y se miden en el mismo mundo, pesos reales."""

from __future__ import annotations

import math
from datetime import date

import pytest
from inversor.adaptadores.base import RepositorioSQLite, repositorios
from inversor.aplicacion import planes as app_planes
from inversor.dominio.planes.escenarios_reales import a_real, inflacion_de, tasa_de
from inversor.dominio.riesgo.escenarios import CLASES

from tests import base_de_prueba

INDICE = {c: k for k, c in enumerate(CLASES)}


def _desvio(esc, clase):
    k = INDICE[clase]
    media = sum(p * f[k] for p, f in zip(esc["p"], esc["R"], strict=True))
    return math.sqrt(sum(p * (f[k] - media) ** 2 for p, f in zip(esc["p"], esc["R"], strict=True)))


@pytest.fixture(scope="module")
def resultado():
    base = base_de_prueba.crear()
    try:
        return app_planes.preparar(RepositorioSQLite(base))
    finally:
        base.close()


@pytest.fixture(scope="module")
def con_dolar_volatil():
    """El CCL oscila mucho y la tasa en pesos y la inflación son estables: el dólar es lo único que se mueve."""
    base = base_de_prueba.crear()
    try:
        repositorios.guardar_serie(base, "dolar:ccl", base_de_prueba.serie(1200, 0.0, onda=0.25), "prueba")
        repositorios.guardar_serie(base, "bcra:badlar", base_de_prueba.serie(25, 0.0, onda=0.0), "prueba")
        repositorios.guardar_serie(base, "bcra:inflacion_mensual", base_de_prueba.serie(2.0, 0.0, onda=0.0), "prueba")
        return app_planes.preparar(RepositorioSQLite(base))
    finally:
        base.close()


class TestPiezas:
    def test_a_real_deflacta_y_aplica_el_dolar(self):
        # +10 % en dólares, dólar +20 %, inflación +10 % → +20 % real
        assert a_real(0.10, 1.20 / 1.10) == pytest.approx(0.20)

    def test_inflacion_compuesta_de_la_ventana(self):
        serie = {"2026-01": 2.0, "2026-02": 3.0, "2026-03": 1.0}
        assert inflacion_de(serie, date(2025, 12, 31), date(2026, 3, 31)) == pytest.approx(1.02 * 1.03 * 1.01 - 1)

    def test_sin_un_mes_de_inflacion_no_hay_dato(self):
        assert inflacion_de({"2026-01": 2.0, "2026-03": 1.0}, date(2025, 12, 31), date(2026, 3, 31)) is None

    def test_tasa_de_la_ventana_usa_la_tasa_vigente_al_empezar_cada_mes(self):
        serie = {"2025-12": 36.0, "2026-01": 24.0}
        esperado = (1 + 0.36 / 12) * (1 + 0.24 / 12) - 1
        assert tasa_de(serie, date(2025, 12, 31), date(2026, 2, 28)) == pytest.approx(esperado)


class TestEscenariosEnPesosReales:
    def test_el_paquete_declara_en_que_mundo_se_eligio(self, resultado):
        pq = resultado["paquete"]
        assert pq["mundo"] == {"3": "pesos_reales", "6": "pesos_reales", "12": "pesos_reales"}
        assert set(pq["escenarios_real"]) == {"3", "6", "12"}

    @pytest.mark.parametrize("h", ["3", "6"])
    def test_a1_los_dolares_quietos_tienen_riesgo(self, resultado, h):
        # Medidos contra la inflación, el dólar quieto sube y baja con el tipo de cambio real: no es una caja fuerte.
        assert _desvio(resultado["paquete"]["escenarios_real"][h], "dolares") > 0.01

    @pytest.mark.parametrize("h", ["3", "6"])
    def test_a2_con_tasa_e_inflacion_estables_el_riesgo_esta_en_el_dolar_y_no_en_los_pesos(self, con_dolar_volatil, h):
        esc = con_dolar_volatil["paquete"]["escenarios_real"][h]
        assert _desvio(esc, "dolares") > 0.08
        assert _desvio(esc, "liquidez") < _desvio(esc, "dolares") / 2
        assert _desvio(esc, "liquidez") < _desvio(esc, "mercado_amplio")

    @pytest.mark.parametrize("h", ["3", "6", "12"])
    def test_los_escenarios_estan_centrados_en_el_esperado_real(self, resultado, h):
        pq = resultado["paquete"]
        esc, mu = pq["escenarios_real"][h], pq["esperado_real"][h]
        for c in CLASES:
            k = INDICE[c]
            media = sum(p * f[k] for p, f in zip(esc["p"], esc["R"], strict=True))
            assert media == pytest.approx(mu[k], abs=2e-3), c

    def test_a4_el_esperado_real_de_la_liquidez_sale_de_su_tasa_y_la_inflacion(self, resultado):
        pq = resultado["paquete"]
        for h in ("3", "6"):
            tasa = pq["r_pesos"][h]["LIQUIDEZ"]
            inflacion = pq["macro"][h]["inflacion"]
            costo = pq["instrumentos"]["LIQUIDEZ"]["costo"]
            esperado = (1 + tasa) / (1 + inflacion) - 1 - costo
            assert pq["esperado_real"][h][INDICE["liquidez"]] == pytest.approx(esperado, abs=1e-6)


class TestPlanes:
    def test_a3_la_chance_de_perderle_a_la_inflacion_sale_de_los_escenarios_reales(self, resultado):
        pq = resultado["paquete"]
        vistos = 0
        for plan in resultado["planes"]:
            if plan["estado"] == "sin_plan" or not plan.get("real"):
                continue
            esc = pq["escenarios_real"][str(plan["horizonte"])]
            w = [plan["clases"].get(c, 0) / 100 for c in CLASES]
            directa = sum(
                p for p, f in zip(esc["p"], esc["R"], strict=True) if sum(x * y for x, y in zip(w, f, strict=True)) < 0
            )
            assert plan["real"]["prob_perder"] == pytest.approx(directa, abs=1e-9)
            vistos += 1
        assert vistos

    def test_a5_el_plan_no_rinde_menos_que_quedarse_en_caucion_si_la_caucion_entra_en_el_tope(self, con_dolar_volatil):
        pq = con_dolar_volatil["paquete"]
        k = INDICE["liquidez"]
        vistos = 0
        for plan in con_dolar_volatil["planes"]:
            if plan["estado"] == "sin_plan" or not plan.get("real"):
                continue
            h = str(plan["horizonte"])
            caucion = pq["esperado_real"][h][k]
            tope = pq["topes"][plan["perfil"]][h]["defecto"]
            esc = pq["escenarios_real"][h]
            solo = [f[k] for f in esc["R"]]
            orden = sorted(zip(solo, esc["p"], strict=True))
            resto, suma = 0.05, 0.0
            for v, p in orden:
                tomar = min(p, resto)
                suma += v * tomar
                resto -= tomar
                if resto <= 1e-12:
                    break
            if -suma / 0.05 > tope:
                continue
            assert plan["real"]["esperado"] >= caucion - pq["robustez"] - 1e-9, (plan["perfil"], h)
            vistos += 1
        assert vistos


class TestRobustezCostosYCrisis:
    """A8, A9 y A10 de la auditoría: robustez, costos y peso de las crisis acordes al plazo."""

    @pytest.mark.parametrize("h", [3, 6])
    def test_a8_la_robustez_escala_con_el_plazo(self, resultado, h):
        pq = resultado["paquete"]
        anual = pq["robustez"]  # lo que se toleraba a 12 meses
        assert pq["robustez_por_plazo"][str(h)] == pytest.approx(anual * h / 12)

    @pytest.mark.parametrize("h", ["3", "6", "12"])
    def test_a10_las_crisis_pesan_segun_el_plazo(self, resultado, h):
        esc = resultado["paquete"]["escenarios_real"][h]
        p, hist, meses = esc["p"], esc["historicos"], int(h)
        episodios = sum(p[hist:-1])
        assert episodios == pytest.approx(1 - (1 - 0.04) ** (meses / 12))
        assert p[-1] == pytest.approx(1 - (1 - 0.03) ** (meses / 12))  # impago: 3 % anual del perfil
        assert sum(p) == pytest.approx(1.0)

    def test_a9_la_letra_que_se_tiene_hasta_el_vencimiento_no_paga_la_venta(self, resultado):
        pq = resultado["paquete"]
        completo = pq["instrumentos"]["SPY"]["costo"]  # ida y vuelta de un CEDEAR
        assert pq["instrumentos"]["S0001"]["costo"] == pytest.approx(completo / 2)
        tasa = pq["r_pesos"]["6"]["S0001"]
        esperado = (1 + tasa) / (1 + pq["macro"]["6"]["inflacion"]) - 1 - completo / 2
        letras = [c["clave"] for c in pq["clases"]].index("pesos")
        assert pq["esperado_real"]["6"][letras] == pytest.approx(esperado, abs=1e-6)
