import random
import unittest
from datetime import date, timedelta

from inversor.config.carga import config as cargar_config
from inversor.dominio.cartera import asignacion as cartera
from inversor.dominio.proyecciones import simulacion as proyecciones
from inversor.dominio.reglas import backtest
from inversor.dominio.renta_fija import flujos as rf_flujos
from inversor.dominio.renta_fija import rendimiento as rf_rendimiento

BONOS_CFG = cargar_config("bonos")


class RentaFija(unittest.TestCase):
    def test_cada_bono_devuelve_exactamente_el_capital(self):
        for ticker in BONOS_CFG["bonos"]:
            with self.subTest(ticker=ticker):
                self.assertAlmostEqual(sum(f["capital"] for f in rf_flujos.flujos(ticker, BONOS_CFG)), 100, places=6)

    def test_primera_cuota_del_2030(self):
        pago = next(f for f in rf_flujos.flujos("GD30", BONOS_CFG) if f["capital"])
        self.assertEqual(pago["fecha"], date(2024, 7, 9))
        self.assertAlmostEqual(pago["capital"], 4)

    def test_tir_y_precio_son_inversos(self):
        liq = date(2026, 12, 9)
        precio = rf_rendimiento.precio_desde_tir("GD35", 0.12, liq, BONOS_CFG)
        self.assertAlmostEqual(rf_rendimiento.analizar("GD35", precio, liq, BONOS_CFG)["tir"], 0.12, places=6)

    def test_mas_precio_es_menos_tir(self):
        liq = date(2026, 12, 9)
        self.assertGreater(
            rf_rendimiento.analizar("AL30", 45, liq, BONOS_CFG)["tir"],
            rf_rendimiento.analizar("AL30", 55, liq, BONOS_CFG)["tir"],
        )

    def test_liquidacion_salta_feriados_y_fines_de_semana(self):
        self.assertEqual(rf_flujos.liquidacion(date(2026, 12, 7), ["12-08"]), date(2026, 12, 9))
        self.assertEqual(rf_flujos.liquidacion(date(2026, 12, 11), []), date(2026, 12, 14))


class PruebaHistorica(unittest.TestCase):
    def setUp(self):
        inicio = date(2015, 1, 1)
        dias = [inicio + timedelta(days=i) for i in range(1500)]
        self.series = {"SPY": [(d, 100 * 1.0004**i) for i, d in enumerate(dias)]}
        self.fechas = backtest.fines_de_mes(self.series["SPY"])[12:]

    def test_la_estrategia_nunca_ve_el_futuro(self):
        vistos = []

        def espia(historia, base):
            vistos.append(historia["SPY"][-1][0])
            return {"SPY": 1.0}

        backtest.simular(self.series, [], espia, {}, 0.0, self.fechas)
        for ultimo, decision in zip(vistos, self.fechas):
            self.assertLessEqual(ultimo, decision)

    def test_los_costos_restan(self):
        def alternar(historia, base):
            return {"SPY": 1.0} if historia["SPY"][-1][0].month % 2 else {}

        sin = backtest.simular(self.series, [], alternar, {}, 0.0, self.fechas)
        con = backtest.simular(self.series, [], alternar, {}, 0.006, self.fechas)
        self.assertLess(sum(r for _, r in con), sum(r for _, r in sin))


BONOS = [
    {"ticker": t, "duracion": d, "volumen": 1000, "spread": s, "ley": ley, "tir": s + 0.045}
    for t, d, s, ley in (
        ("AL30", 1.4, 0.11, "local"),
        ("GD30", 1.45, 0.09, "ny"),
        ("GD35", 4.4, 0.085, "ny"),
        ("AE38", 3.4, 0.11, "local"),
    )
]
LETRAS = [{"ticker": "S1", "dias": 120, "volumen": 5e9, "real": 0.005, "tem": 0.024, "vence": "2027-04-30"}]


class Cartera(unittest.TestCase):
    def setUp(self):
        self.perfil = cargar_config("perfil")

    def verificar(self, filas):
        limites = self.perfil["limites"]
        self.assertAlmostEqual(sum(f["peso"] for f in filas), 100, places=6)
        for f in filas:
            self.assertGreaterEqual(f["peso"], -1e-9)
            if f["ticker"] != cartera.LIQUIDEZ:
                self.assertLessEqual(f["peso"], limites["max_por_instrumento"] + 1e-6, f["ticker"])
        tesoro = sum(
            f["peso"]
            for f in filas
            if f["clase"] == "bonos_usd" or (f["clase"] == "pesos" and f["ticker"] != cartera.LIQUIDEZ)
        )
        self.assertLessEqual(tesoro, limites["max_deuda_tesoro_ar"] + 1e-6)
        for tema in cartera.TEMAS:
            self.assertLessEqual(sum(f["peso"] for f in filas if f["clase"] == tema), limites["max_por_tema"] + 1e-6)
        liquido = next(f["peso"] for f in filas if f["ticker"] == cartera.LIQUIDEZ)
        self.assertGreaterEqual(liquido, limites["min_liquidez"] - 1e-6)

    def test_cartera_base_cumple_limites(self):
        filas, _ = cartera.construir(self.perfil, BONOS, LETRAS)
        self.verificar(filas)

    def test_ningun_ajuste_de_la_ia_rompe_los_limites(self):
        azar = random.Random(1)
        objetivos = [
            "SPY",
            "VEA",
            "QQQ",
            "XLE",
            "GLD",
            "mercado_amplio",
            "tecnologia_ia",
            "energia",
            "refugio",
            "bonos_usd",
            "pesos",
            "INVENTADO",
        ]
        for _ in range(500):
            ajustes = [
                {"objetivo": azar.choice(objetivos), "delta_pp": azar.uniform(-80, 80), "motivo": "x"}
                for _ in range(azar.randint(1, 6))
            ]
            filas, _ = cartera.construir(self.perfil, BONOS, LETRAS, ajustes=ajustes)
            self.verificar(filas)

    def test_un_ajuste_grande_se_recorta_a_la_banda(self):
        filas, recortes = cartera.construir(
            self.perfil, BONOS, LETRAS, ajustes=[{"objetivo": "QQQ", "delta_pp": 40, "motivo": "x"}]
        )
        self.assertLessEqual(next(f["peso"] for f in filas if f["ticker"] == "QQQ"), 15 + 1e-9)
        self.assertTrue(recortes)

    def test_elige_bonos_distintos_y_uno_de_nueva_york(self):
        elegidos = cartera.elegir_bonos(BONOS, self.perfil["bonos"])
        self.assertEqual(len(elegidos), 2)
        self.assertIn("ny", [b["ley"] for b in elegidos])
        self.assertNotEqual(elegidos[0]["ticker"][2:], elegidos[1]["ticker"][2:])

    def test_si_ningun_bono_cumple_las_reglas_se_dice(self):
        filas, recortes = cartera.construir(self.perfil, [{**b, "volumen": 0} for b in BONOS], LETRAS)
        self.verificar(filas)
        self.assertFalse([f for f in filas if f["clase"] == "bonos_usd"])
        self.assertTrue([r for r in recortes if "Ningún bono" in r])

    def test_las_compras_no_superan_el_aporte(self):
        filas, _ = cartera.construir(self.perfil, BONOS, LETRAS)
        precios = {
            "SPY": 20000,
            "VEA": 11000,
            "QQQ": 55000,
            "XLE": 54000,
            "GLD": 12000,
            "AL30": 843,
            "GD35": 1100,
            "S1": 1.3,
        }
        compras, sobra = cartera.compras(filas, 500000, precios)
        self.assertAlmostEqual(sum(c["monto"] for c in compras) + sobra, 500000, places=4)
        self.assertGreaterEqual(sobra, 0)


class Proyecciones(unittest.TestCase):
    supuestos = {
        "tir_bonos": 0.1,
        "prob_default": 0.03,
        "recupero": 0.4,
        "tem": 0.024,
        "tem_real": 0.005,
        "deval_techo": 0.03,
        "salto": 0.3,
        "escenarios_pesos": {"acompaña_inflacion": 60, "va_al_techo_de_banda": 30, "salto_cambiario": 10},
    }
    historia = [
        {"mes": f"20{10 + i // 12}-{i % 12 + 1:02d}", "mercado_amplio": 0.02 if i % 3 else -0.03} for i in range(60)
    ]

    def test_misma_semilla_mismo_resultado_y_percentiles_ordenados(self):
        args = (self.historia, self.supuestos, {"mercado_amplio": 60, "bonos_usd": 40}, 300)
        a = proyecciones.simular(*args, anios=5, caminos=300)
        b = proyecciones.simular(*args, anios=5, caminos=300)
        self.assertEqual(a["p50"], b["p50"])
        for bajo, medio, alto in zip(a["p10"], a["p50"], a["p90"]):
            self.assertLessEqual(bajo, medio)
            self.assertLessEqual(medio, alto)

    def test_sin_rendimiento_queda_lo_aportado(self):
        quieta = [{"mes": f"2020-{i:02d}", "mercado_amplio": 0.0} for i in range(1, 13)]
        r = proyecciones.simular(quieta, self.supuestos, {"mercado_amplio": 100}, 100, anios=2, caminos=20)
        self.assertAlmostEqual(r["p50"][-1], 2400)
        self.assertEqual(r["prob_perdida"], 0)


if __name__ == "__main__":
    unittest.main()
