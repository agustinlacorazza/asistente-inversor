"""P2 y P3: cuentas hechas a mano."""

import unittest
from datetime import date, timedelta

from inversor.config.carga import config as cargar_config
from inversor.dominio.proyecciones import expectativas
from inversor.dominio.renta_fija import flujos as rf_flujos
from inversor.dominio.renta_fija import rendimiento as rf_rendimiento
from inversor.dominio.riesgo import escenarios
from inversor.dominio.riesgo import medidas as riesgo
from inversor.nucleo.fechas import sumar_meses

BONOS_CFG = cargar_config("bonos")


class Riesgo(unittest.TestCase):
    def test_var_cvar_y_percentiles_a_mano(self):
        # 5% de cola: entra entero el -20% (3%) y 2 de los 4 puntos del -10%.
        r = [0.05, -0.20, 0.10, -0.10]
        p = [0.50, 0.03, 0.43, 0.04]
        m = riesgo.metricas(r, p)
        self.assertAlmostEqual(m["cvar"], (0.03 * 0.20 + 0.02 * 0.10) / 0.05)
        self.assertAlmostEqual(m["var"], 0.10)
        self.assertAlmostEqual(m["esperado"], 0.025 - 0.006 + 0.043 - 0.004)
        self.assertEqual((m["p10"], m["p50"], m["p90"]), (0.05, 0.05, 0.10))
        self.assertAlmostEqual(m["prob_perdida"], 0.07)
        self.assertEqual(m["peor"], 1)
        self.assertAlmostEqual(riesgo.cvar(r, p), m["cvar"])

    def test_las_contribuciones_suman_el_cvar(self):
        R = [[0.02, 0.01], [-0.30, 0.02], [0.10, -0.15], [0.04, 0.0], [-0.05, -0.04]]
        p = [0.2, 0.02, 0.08, 0.4, 0.3]
        w = [0.6, 0.4]
        r = riesgo.rendimientos(R, w)
        self.assertAlmostEqual(r[1], -0.172)
        aportes = riesgo.contribuciones(R, p, w)
        self.assertAlmostEqual(sum(aportes), riesgo.metricas(r, p)["cvar"])


class Escenarios(unittest.TestCase):
    def test_ventanas_superpuestas_sin_pasar_la_fecha_de_corte(self):
        fines = [date(2024, m, 28) for m in range(1, 8)]
        self.assertEqual(len(escenarios.ventanas(fines, 3)), 4)
        self.assertEqual(escenarios.ventanas(fines, 3, hasta=date(2024, 5, 28))[-1], (fines[1], fines[4]))

    def test_recentrado_y_peso_del_estres(self):
        columnas = {"mercado_amplio": [0.10, -0.10, 0.03], "pesos": [0.02, 0.02, -0.08]}
        estres = [("crisis", {"mercado_amplio": -0.5, "pesos": -0.3})]
        m = escenarios.matriz(columnas, ["a", "b", "c"], estres, 0.04, {"mercado_amplio": 0.02, "pesos": 0.01})
        self.assertAlmostEqual(sum(m["p"]), 1)
        self.assertAlmostEqual(m["p"][-1], 0.04)
        self.assertAlmostEqual(m["p"][0], 0.32)
        self.assertEqual(m["nombres"], ["a", "b", "c", "crisis"])
        for clase, esperado in (("mercado_amplio", 0.02), ("pesos", 0.01)):
            k = escenarios.CLASES.index(clase)
            self.assertAlmostEqual(sum(p * fila[k] for p, fila in zip(m["p"], m["R"])), esperado)
        cripto = escenarios.CLASES.index("cripto")
        self.assertEqual({fila[cripto] for fila in m["R"]}, {0.0})  # clase sin datos: nunca suma

    def test_el_factor_de_seguridad_agranda_los_desvios_sin_mover_el_centro(self):
        columnas = {"energia": [0.10, -0.10]}
        a = escenarios.matriz(columnas, ["a", "b"], [], 0.04, {"energia": 0.01})
        b = escenarios.matriz(columnas, ["a", "b"], [], 0.04, {"energia": 0.01}, factor=1.5)
        k = escenarios.CLASES.index("energia")
        self.assertAlmostEqual(b["R"][0][k] - 0.01, 1.5 * (a["R"][0][k] - 0.01))

    def test_empalme_con_el_sustituto(self):
        propia = [(date(2024, 3, 1), 200.0), (date(2024, 4, 1), 220.0)]
        otra = [(date(2024, 1, 2), 50.0), (date(2024, 3, 1), 80.0), (date(2024, 4, 1), 90.0)]
        unida = escenarios.empalmar(propia, otra)
        self.assertEqual([d for d, _ in unida], [date(2024, 1, 2), date(2024, 3, 1), date(2024, 4, 1)])
        self.assertAlmostEqual(unida[0][1], 125.0)  # mismo rendimiento que el sustituto
        self.assertEqual(escenarios.empalmar([], otra), [])  # sin precio propio no se inventa


class Expectativas(unittest.TestCase):
    def test_letra_de_90_dias_con_el_dolar_quieto(self):
        r_pesos = 1.024**3 - 1
        mu = expectativas.pesos_en_dolares(r_pesos, [("quieto", 1.0, 0.0)], 0.0)
        self.assertAlmostEqual(mu, 1.024**3 - 1)
        con_salto = expectativas.pesos_en_dolares(r_pesos, [("quieto", 0.5, 0.0), ("salto", 0.5, 0.25)], 0.01)
        self.assertAlmostEqual(con_salto, 0.5 * r_pesos + 0.5 * ((1 + r_pesos) / 1.25 - 1) - 0.01)

    def test_escenarios_del_dolar(self):
        """A 12 meses valen las probabilidades del perfil; a 3 meses los saltos pesan un cuarto."""
        pesos = {"acompaña_inflacion": 60, "va_al_techo_de_banda": 30, "salto_cambiario": 10}

        def a(meses):
            return {
                n: (q, d)
                for n, q, d in expectativas.ccl_escenarios(
                    pesos, meses=meses, inflacion_mensual=0.02, techo=0.15, salto=0.30
                )
            }

        anual = a(12)
        self.assertAlmostEqual(anual["acompaña_inflacion"][0], 0.6)
        self.assertAlmostEqual(anual["va_al_techo_de_banda"][0], 0.3)
        trimestre = a(3)
        self.assertAlmostEqual(trimestre["acompaña_inflacion"][1], 1.02**3 - 1)
        self.assertAlmostEqual(trimestre["va_al_techo_de_banda"][0], 0.3 / 4)
        self.assertAlmostEqual(trimestre["salto_cambiario"][0], 0.1 / 4)
        self.assertAlmostEqual(trimestre["va_al_techo_de_banda"][1], 0.15)
        self.assertAlmostEqual(trimestre["salto_cambiario"][1], 0.30)
        self.assertAlmostEqual(sum(q for q, _ in trimestre.values()), 1.0)

    def test_bono_con_tir_constante_es_carry(self):
        """Con la misma TIR a la salida, rinde la TIR llevada al plazo (cupón cobrado incluido, sin reinvertir)."""
        liq = date(2026, 12, 9)
        precio = rf_rendimiento.precio_desde_tir("AL30", 0.10, liq, BONOS_CFG)
        hpr = rf_rendimiento.hpr("AL30", precio, 0.10, liq, 6, BONOS_CFG)
        fin = sumar_meses(liq, 6)
        cobrado = sum(
            f["interes"] + f["capital"] for f in rf_flujos.flujos("AL30", BONOS_CFG) if liq < f["fecha"] <= fin
        )
        self.assertGreater(cobrado, 0)  # en enero paga cupón y amortización
        self.assertAlmostEqual(
            hpr, (cobrado + rf_rendimiento.precio_desde_tir("AL30", 0.10, fin, BONOS_CFG)) / precio - 1
        )
        self.assertAlmostEqual(hpr, 1.10**0.5 - 1, delta=0.008)  # AL30 devuelve capital y no se reinvierte
        self.assertLess(
            rf_rendimiento.hpr("AL30", precio, 0.20, liq, 6, BONOS_CFG), hpr
        )  # si sube la tasa, rinde menos

    def test_sumar_meses(self):
        self.assertEqual(sumar_meses(date(2026, 11, 30), 3), date(2027, 2, 28))
        self.assertEqual(sumar_meses(date(2026, 12, 8), 6), date(2027, 6, 8))

    def test_tasa_sin_riesgo_y_beta(self):
        self.assertAlmostEqual(expectativas.tasa_libre(4.0, 3), 1.04**0.25 - 1)
        dias = [date(2022, 1, 3) + timedelta(days=i) for i in range(1500)]
        spy = [(d, 100 * 1.01 ** (i % 14)) for i, d in enumerate(dias)]
        doble = [(d, 50 * (p / 100) ** 2) for d, p in spy]
        self.assertAlmostEqual(expectativas.beta(spy, spy, dias[-1]), 1.0)
        self.assertGreater(expectativas.beta(doble, spy, dias[-1]), 1.4)  # cerca de 2, ajustada hacia 1
        self.assertIsNone(expectativas.beta(spy[:100], spy, dias[99]))

    def test_sin_prima_las_acciones_rinden_la_tasa_sin_riesgo(self):
        self.assertEqual(expectativas.accion(0.01, 1.3, None, 6, 0.012), 0.01 - 0.012)
        self.assertAlmostEqual(expectativas.accion(0.01, 1.3, 0.046, 6, 0.012), 0.01 + 1.3 * 0.023 - 0.012)


if __name__ == "__main__":
    unittest.main()
