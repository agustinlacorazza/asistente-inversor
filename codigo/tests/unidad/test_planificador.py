import copy
import json
import random
import unittest
from datetime import timedelta

from inversor.adaptadores.base import RepositorioSQLite, repositorios
from inversor.aplicacion import planes as app_planes
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.carga import planes_config
from inversor.dominio.planes import armado as planes_armado
from inversor.dominio.planes import calculo as planes
from inversor.dominio.planes import planificador as pl
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.nucleo.fechas import hoy as hoy_actual

from tests import base_de_prueba


def perfil():
    return cargar_perfil()


def letras(base, plazos):
    """Reemplaza las letras de la base: [(ticker, días hasta el vencimiento, TEM %)]."""
    hoy = hoy_actual()
    repositorios.guardar_foto(
        base,
        "letras",
        {
            "fechaActualizacion": hoy.isoformat(),
            "letras": [
                {
                    "ticker": t,
                    "fechaVencimiento": (hoy + timedelta(days=d)).isoformat(),
                    "temPorcentaje": tem,
                    "teaPorcentaje": ((1 + tem / 100) ** 12 - 1) * 100,
                    "tnaPorcentaje": tem * 12,
                    "volumenEfectivoArs": 5e10,
                }
                for t, d, tem in plazos
            ],
        },
    )
    repositorios.guardar_foto(base, "arg_notes", {t: {"c": 105, "v": 1e9, "var": 0} for t, _, _ in plazos})
    base.commit()


def _donde_se_decide(resultado):
    """Las métricas del mundo en que se eligió el plan y vive su tope: pesos reales si hay inflación histórica."""
    real = resultado.get("real")
    return real if real and "cvar" in real else resultado["metricas"]


class ConPlanes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = base_de_prueba.crear()
        cls.repo = RepositorioSQLite(cls.base)
        letras(cls.base, [("S0001", 75, 2.4), ("S0002", 170, 2.5)])
        cls.cfg = planes_config()
        cls.resultado = planes_armado.generar(app_planes._dia(cls.repo, perfil(), cls.cfg), perfil(), cls.cfg)
        cls.paquete = cls.resultado["paquete"]


class Planificador(ConPlanes):
    def test_dos_corridas_dan_el_mismo_json_y_la_misma_huella(self):
        otra = planes_armado.generar(app_planes._dia(self.repo, perfil(), self.cfg), perfil(), self.cfg)
        self.assertEqual(json.dumps(otra, sort_keys=True), json.dumps(self.resultado, sort_keys=True))

    def test_salen_los_cuatro_planes_y_el_paquete_es_chico(self):
        self.assertEqual(
            {(p["perfil"], p["horizonte"]) for p in self.resultado["planes"]},
            {("moderado", 3), ("moderado", 6), ("alto", 3), ("alto", 6)},
        )
        self.assertLess(len(json.dumps(self.paquete)), 500_000)

    def test_ningun_plan_sugerido_viola_un_limite_ni_el_tope(self):
        azar = random.Random(12)
        casos = [(n, h) for n in ("moderado", "alto") for h in (3, 6)]
        for _ in range(500):
            nombre, h = azar.choice(casos)
            topes = self.paquete["topes"][nombre][str(h)]
            if topes["minimo"] is None or topes["minimo"] > topes["maximo"]:
                continue
            tope = azar.uniform(topes["minimo"], topes["maximo"])
            r = planes.calcular(self.paquete, nombre, h, azar.uniform(1e3, 5e8), tope=tope)
            self.assertEqual(r["estado"], "ok")
            self.assertEqual(r["infracciones"], [])
            self.assertLessEqual(_donde_se_decide(r)["cvar"], tope + 1e-9)
            self.assertAlmostEqual(sum(r["clases"].values()), 100)

    def test_un_ajuste_al_azar_se_acepta_solo_si_cumple_los_limites(self):
        azar = random.Random(34)
        limites = self.paquete["limites"]["moderado"]["3"]
        rechazados = aceptados = 0
        for i in range(4500):
            if i % 2:  # reparto cualquiera
                cortes = sorted(azar.randrange(0, 101, 5) for _ in range(len(CLASES) - 1))
                pesos = [b - a for a, b in zip([0] + cortes, cortes + [100])]
            else:  # reparto prudente: algo de riesgo y el resto en dólares
                partes = {c: azar.choice((0, 0, 0, 5, 10)) for c in CLASES if limites["max_clase"][c] > 0}
                partes["liquidez"] = 5
                partes["dolares"] = 0
                partes["dolares"] = 100 - sum(partes.values())
                pesos = [partes.get(c, 0) for c in CLASES]
            r = planes.calcular(self.paquete, "moderado", 3, 1e6, manual=dict(zip(CLASES, pesos)))
            if r["infracciones"]:
                rechazados += 1
                continue
            aceptados += 1
            for clase, peso in zip(CLASES, pesos):
                self.assertLessEqual(peso, limites["max_clase"][clase] + 1e-6)
            self.assertLessEqual(sum(pesos[CLASES.index(c)] for c in pl.ARGENTINA), 40)
            self.assertLessEqual(sum(pesos[CLASES.index(c)] for c in pl.RENTA_VARIABLE), 60)
            self.assertLessEqual(_donde_se_decide(r)["cvar"], r["tope"]["cvar"] + 1e-9)
        self.assertGreater(rechazados, 0)
        self.assertGreater(aceptados, 20)

    def test_mas_riesgo_aceptado_nunca_baja_el_rendimiento_esperado(self):
        for nombre in ("moderado", "alto"):
            for h in (3, 6):
                topes = self.paquete["topes"][nombre][str(h)]
                if topes["minimo"] is None or topes["minimo"] > topes["maximo"]:
                    continue
                previo = float("-inf")
                for i in range(21):
                    tope = topes["minimo"] + (topes["maximo"] - topes["minimo"]) * i / 20
                    r = planes.calcular(self.paquete, nombre, h, 1e6, tope=tope)
                    self.assertGreaterEqual(r["metricas"]["esperado"], previo - 1e-5)
                    previo = r["metricas"]["esperado"]

    def test_el_alto_no_rinde_menos_que_el_moderado(self):
        por = {(p["perfil"], p["horizonte"]): p for p in self.resultado["planes"]}
        for h in (3, 6):
            moderado, alto = por["moderado", h], por["alto", h]
            if moderado["metricas"] and alto["metricas"]:
                margen = self.cfg["robustez_pp"] / 100 + 1e-5
                self.assertGreaterEqual(alto["metricas"]["esperado"], moderado["metricas"]["esperado"] - margen)

    def test_no_se_puede_subir_el_tope_ni_poner_un_monto_invalido(self):
        topes = self.paquete["topes"]["alto"]["3"]
        with self.assertRaises(ValueError):
            planes.calcular(self.paquete, "alto", 3, 1e6, tope=topes["maximo"] + 0.01)
        for monto in (0, -1, 1e10, float("nan"), "100"):
            with self.assertRaises(ValueError):
                planes.calcular(self.paquete, "alto", 3, monto)
        with self.assertRaises(ValueError):
            planes.calcular(self.paquete, "alto", 3, 1e6, manual={"oro": 100})

    def test_monto_chico_queda_liquido_y_monto_enorme_avisa_la_liquidez(self):
        plan = {"mercado_amplio": 30, "liquidez": 70}
        chico = planes.calcular(self.paquete, "alto", 3, 100, manual=plan)
        self.assertTrue(any("no alcanza" in a for a in chico["avisos"]))
        self.assertAlmostEqual(sum(c["monto"] for c in chico["compras"]) + chico["sin_asignar"], 100)
        enorme = planes.calcular(self.paquete, "alto", 3, 9e9, manual=plan)
        self.assertTrue(any("liquidez de SPY" in a for a in enorme["avisos"]))

    def test_cada_instrumento_esperado_tiene_fuente(self):
        for expectativas in self.paquete["expectativas"].values():
            for ticker, e in expectativas.items():
                self.assertTrue(e["fuentes"], ticker)
                self.assertIn(e["confianza"], ("alta", "media", "baja"))

    def test_sin_prima_las_acciones_rinden_la_tasa_sin_riesgo_y_se_avisa(self):
        cfg = copy.deepcopy(self.cfg)
        cfg["prima_acciones"] = {"valor_anual_pct": None, "fuente": None, "fecha": None}
        sin = planes_armado.generar(app_planes._dia(self.repo, perfil(), cfg), perfil(), cfg)["paquete"]
        self.assertAlmostEqual(sin["expectativas"]["3"]["SPY"]["componentes"]["prima"], 0)
        self.assertTrue(any("prima" in a for a in sin["avisos"]))

    def test_la_prima_de_la_configuracion_tiene_fuente_y_fecha(self):
        prima = self.cfg["prima_acciones"]
        self.assertGreater(prima["valor_anual_pct"], 0)
        self.assertTrue(prima["fuente"] and prima["fecha"])
        self.assertGreater(self.paquete["expectativas"]["3"]["SPY"]["componentes"]["prima"], 0)

    def test_con_prima_las_acciones_rinden_mas(self):
        cfg = copy.deepcopy(self.cfg)
        cfg["prima_acciones"] = {"valor_anual_pct": 5, "fuente": "prueba", "fecha": "2026-12-01"}
        con = planes_armado.generar(app_planes._dia(self.repo, perfil(), cfg), perfil(), cfg)["paquete"]
        self.assertGreater(con["expectativas"]["3"]["SPY"]["mu"], self.paquete["expectativas"]["3"]["SPY"]["mu"])

    def test_dolares_sin_invertir_no_se_mueven_y_se_pueden_apagar(self):
        k = CLASES.index("dolares")
        columna = {round(fila[k], 6) for fila in self.paquete["escenarios"]["3"]["R"]}
        self.assertEqual(len(columna), 1)
        cfg = copy.deepcopy(self.cfg)
        cfg["permitir_dolares"] = False
        sin = planes_armado.generar(app_planes._dia(self.repo, perfil(), cfg), perfil(), cfg)["paquete"]
        self.assertEqual(sin["limites"]["moderado"]["3"]["max_clase"]["dolares"], 0)

    def test_ninguna_perdida_supera_el_100_por_ciento(self):
        for escenarios in self.paquete["escenarios"].values():
            self.assertGreaterEqual(min(min(fila) for fila in escenarios["R"]), -1)

    def test_seguimiento_con_calendario_y_disparadores(self):
        plan = next(p for p in self.resultado["planes"] if p["posiciones"])
        self.assertTrue(any(d["tipo"] == "caida" for d in plan["disparadores"]))
        fechas = [e["fecha"] for e in plan["calendario"]]
        self.assertEqual(fechas, sorted(fechas))


class Inmunizacion(unittest.TestCase):
    def elegida(self, plazos, meses):
        base = base_de_prueba.crear()
        letras(base, plazos)
        dia = app_planes._dia(RepositorioSQLite(base), perfil(), planes_config())
        dentro, faltan = dia.instrumentos(meses)
        return [i["ticker"] for i in dentro.get("pesos", [])], faltan

    def test_a_tres_meses_la_de_mayor_tasa_que_vence_dentro_de_los_ultimos_30_dias(self):
        tickers, _ = self.elegida([("CORTA", 40, 3.5), ("BIEN", 70, 2.2), ("MEJOR", 85, 2.4), ("LARGA", 150, 3.0)], 3)
        self.assertEqual(tickers, ["MEJOR"])

    def test_si_no_hay_la_mas_cercana_antes_del_plazo(self):
        tickers, _ = self.elegida([("CORTA", 30, 3.5), ("MEDIA", 45, 2.0), ("LARGA", 200, 3.0)], 3)
        self.assertEqual(tickers, ["MEDIA"])

    def test_si_todas_vencen_despues_no_hay_letra(self):
        tickers, faltan = self.elegida([("LARGA", 200, 3.0)], 3)
        self.assertEqual(tickers, [])
        self.assertIn("pesos", faltan)


class Sensibilidad(unittest.TestCase):
    def test_el_atajo_del_cvar_coincide_con_reevaluar_la_grilla(self):
        azar = random.Random(5)
        filas = [[azar.uniform(-0.3, 0.3) for _ in CLASES] for _ in range(60)]
        m = {"R": filas, "p": [1 / 60] * 60}
        mu = [sum(f[k] for f in filas) / 60 for k in range(len(CLASES))]
        k, delta = CLASES.index("energia"), 0.04
        movida = {"R": [[x + (delta if i == k else 0) for i, x in enumerate(f)] for f in filas], "p": m["p"]}
        ev, otro = pl.Evaluador(m, mu), pl.Evaluador(movida, [x + (delta if i == k else 0) for i, x in enumerate(mu)])
        for _ in range(200):
            cortes = sorted(azar.randrange(0, 101, 10) for _ in range(len(CLASES) - 1))
            w = [b - a for a, b in zip([0] + cortes, cortes + [100])]
            (e0, r0), (e1, r1) = ev(w), otro(w)
            self.assertAlmostEqual(r1, r0 - w[k] / 100 * delta)
            self.assertAlmostEqual(e1, e0 + w[k] / 100 * delta)


class Eleccion(unittest.TestCase):
    def test_entre_rendimientos_indistinguibles_gana_el_de_menor_riesgo(self):
        curva = [("a", 0.01, 0.02), ("b", 0.030, 0.05), ("c", 0.032, 0.09), ("d", 0.05, 0.20)]
        self.assertEqual(pl.elegir(curva, 0.10, 0.0025)[0], "b")
        self.assertEqual(pl.elegir(curva, 0.03, 0.0025)[0], "a")
        self.assertIsNone(pl.elegir(curva, 0.01, 0.0025))


class DatosFaltantes(unittest.TestCase):
    def test_sin_ccl_no_hay_plan_ni_numeros(self):
        base = base_de_prueba.crear()
        base.execute("DELETE FROM series WHERE serie='dolar:ccl'")
        r = app_planes.preparar(RepositorioSQLite(base))
        self.assertEqual(r["paquete"]["estado"], "sin_plan")
        self.assertIn("CCL", r["paquete"]["motivo"])
        self.assertTrue(all(p["estado"] == "sin_plan" and p["metricas"] is None for p in r["planes"]))


if __name__ == "__main__":
    unittest.main()


class EnPesosReales(ConPlanes):
    def test_el_paquete_trae_la_macro_de_cada_plazo(self):
        for h in ("3", "6", "12"):
            macro = self.paquete["macro"][h]
            self.assertGreater(macro["inflacion"], 0)
            self.assertAlmostEqual(sum(e["p"] for e in macro["escenarios"]), 1.0)

    def test_cada_plan_dice_cuanto_rinde_contra_la_inflacion(self):
        for nombre, h in (("moderado", 3), ("alto", 6), ("largo", 12)):
            r = planes.calcular(self.paquete, nombre, h, 1_000_000)
            real = r["real"]
            self.assertIsNotNone(real, (nombre, h))
            self.assertTrue(0 <= real["prob_perder"] <= 1)
            # En pesos reales = (1 + pesos) / (1 + inflación): con el dólar esperado por arriba de la inflación,
            # lo que rinde en dólares rinde más en pesos que en dólares.
            self.assertLess(abs(real["esperado"]), 1.0)
            self.assertAlmostEqual(real["inflacion"], self.paquete["macro"][str(h)]["inflacion"])
