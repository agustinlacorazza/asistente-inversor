"""A7: la prueba histórica en pesos reales y el rango 10-90 calibrado con una regla fija."""

import copy
import unittest
from datetime import date

from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import mercado
from inversor.config.carga import config, planes_config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.planes import validacion
from inversor.dominio.planes.escenarios_reales import inflacion_de
from inversor.dominio.planes.historia import Historia
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.dominio.riesgo.escenarios import cambio
from inversor.nucleo.fechas import hoy as hoy_actual

from tests import base_de_prueba


def fila(realizado, i, esperado=0.0, p10=-0.05, p90=0.05):
    return {
        "perfil": "alto",
        "w": (100,),
        "fecha": date(2015 + i // 12, 1 + i % 12, 1),
        "realizado": realizado,
        "referencia": -1.0,
        "var": 0.05,
        "esperado": esperado,
        "cvar": 0.08,
        "p10": p10,
        "p90": p90,
        "bonos_reales": False,
    }


def reparto_parejo(n):
    """Realizados repartidos parejo entre −10 % y +10 %, en orden mezclado (las dos mitades se parecen)."""
    return [-0.1 + 0.2 * ((i * 7) % 20) / 19 for i in range(n)]


class CalibracionDelRango(unittest.TestCase):
    """Regla fija, escrita antes de mirar resultados (doc estructural §C3):
    el menor factor, en pasos de 0,1, que lleva la cobertura 10–90 a 75 % o más en la mitad vieja de la historia;
    después se mide en la mitad nueva y, si no llega al 70 %, el plan lo dice."""

    def _resumir(self, p10, p90, n=120):
        filas = [fila(r, i, p10=p10, p90=p90) for i, r in enumerate(reparto_parejo(n))]
        return validacion.resumir(filas, "alto", 3, 0)

    def test_un_rango_que_ya_cubre_no_se_toca(self):
        r = self._resumir(-0.09, 0.09)
        self.assertEqual(r["factor_rango"], 1.0)
        self.assertTrue(r["pasa_cobertura"])

    def test_un_rango_angosto_se_ensancha_hasta_cubrir_en_la_mitad_vieja(self):
        r = self._resumir(-0.04, 0.04)  # cubre ~40 %
        self.assertGreater(r["factor_rango"], 1.0)
        self.assertGreaterEqual(r["cobertura_vieja"], 0.75)
        self.assertLessEqual(r["factor_rango"] - 0.1, 3.0)
        # el factor elegido es el menor que cumple (con 0,1 menos no llegaba)
        self.assertLess(r["cobertura_vieja_sin_un_paso"], 0.75)

    def test_la_cobertura_se_valida_en_la_mitad_nueva(self):
        r = self._resumir(-0.04, 0.04)
        self.assertIn("cobertura_nueva", r)
        self.assertEqual(r["pasa_cobertura"], r["cobertura_nueva"] >= 0.70)

    def test_si_la_mitad_nueva_no_confirma_el_plan_dice_que_el_rango_es_poco_confiable(self):
        parejo = reparto_parejo(60)
        # mitad vieja tranquila (todo adentro de ±3 %), mitad nueva muy volátil
        filas = [fila(parejo[i] * 0.3 if i < 60 else parejo[i - 60] * 3.0, i, p10=-0.05, p90=0.05) for i in range(120)]
        r = validacion.resumir(filas, "alto", 3, 0)
        self.assertFalse(r["pasa_cobertura"])
        self.assertTrue(any("poco confiable" in a for a in r["avisos"]))

    def test_el_factor_del_plan_en_vivo_es_el_mayor_de_los_dos(self):
        filas = [fila(r, i, p10=-0.04, p90=0.04) for i, r in enumerate(reparto_parejo(120))]
        r = validacion.resumir(filas, "alto", 3, 0)
        self.assertEqual(validacion.factor_en_vivo(r), max(r["factor"], r["factor_rango"]))


class PruebaHistoricaEnPesosReales(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = copy.deepcopy(planes_config())
        cls.cfg["grilla"] = {"paso_grueso": 20, "paso_fino": 10, "vueltas_max": 1, "puntos_frontera_max": 100}
        cls.cfg["inicio_validacion_anios_despues"] = 3
        cls.perfil = cargar_perfil()
        cls.base = base_de_prueba.crear()
        repo = RepositorioSQLite(cls.base)
        hoy = hoy_actual()
        datos_bonos = config("bonos")
        analizados = mercado.bonos(repo, liquidacion(hoy, datos_bonos["feriados_fijos"]), hoy=hoy)[0]
        cls.h = Historia(cls.perfil, cls.cfg, hoy, config("universo"), datos_bonos, analizados, repo.leer_serie)
        cls.filas = validacion.decisiones_desde_historia(cls.h, cls.perfil, cls.cfg, 3)

    def test_la_prueba_se_hace_en_pesos_reales(self):
        self.assertTrue(self.h.real)
        self.assertGreater(len(self.filas), 10)

    def test_lo_realizado_es_sobre_la_inflacion_que_de_verdad_hubo(self):
        t = self.filas[len(self.filas) // 2]["fecha"]
        fines = self.h.fines
        fin = fines[fines.index(t) + 3]
        decision = {"fecha": t, "carry": None, "r_pesos": 0.05, "rf": 0.01}
        neto, _ = self.h.realizado(decision, 3, fin)
        infl = inflacion_de(self.h.inflacion, t, fin)
        dolar = cambio(self.h.ccl, t, fin)
        factor = (1 + dolar) / (1 + infl)
        # dólares quietos: ganan o pierden contra la inflación lo que se movió el tipo de cambio real
        self.assertAlmostEqual(neto["dolares"], (1 - self.h.costo["dolares"]) * factor - 1, places=9)
        self.assertAlmostEqual(neto["irx"], (1 + 0.01) * factor - 1, places=9)
        self.assertAlmostEqual(neto["liquidez"], (1 + 0.05) / (1 + infl) - 1 - self.h.costo["liquidez"], places=9)

    def test_los_dolares_quietos_no_tienen_realizado_constante(self):
        t = self.filas[0]["fecha"]
        realizados = set()
        for i, f in enumerate(self.h.fines):
            if f < t or i + 3 >= len(self.h.fines):
                continue
            neto, _ = self.h.realizado({"fecha": f, "carry": None, "r_pesos": None, "rf": 0.0}, 3, self.h.fines[i + 3])
            if neto["dolares"] is not None:
                realizados.add(round(neto["dolares"], 6))
        self.assertGreater(len(realizados), 5)

    def test_sin_inflacion_historica_la_prueba_vuelve_al_mundo_anterior(self):
        repo = RepositorioSQLite(base_de_prueba.crear())
        hoy = hoy_actual()
        datos_bonos = config("bonos")
        analizados = mercado.bonos(repo, liquidacion(hoy, datos_bonos["feriados_fijos"]), hoy=hoy)[0]

        def sin_inflacion(nombre, **kw):
            return [] if nombre == "bcra:inflacion_mensual" else repo.leer_serie(nombre, **kw)

        h = Historia(self.perfil, self.cfg, hoy, config("universo"), datos_bonos, analizados, sin_inflacion)
        self.assertFalse(h.real)

    def test_el_resultado_dice_en_que_mundo_se_probo(self):
        v = validacion.correr_desde_historia(self.h, {}, [], hoy_actual(), self.perfil, self.cfg, log=lambda *a: None)
        self.assertEqual(v["mundo"], "pesos_reales")
        self.assertIn("factor_rango", v["resultados"][0])
