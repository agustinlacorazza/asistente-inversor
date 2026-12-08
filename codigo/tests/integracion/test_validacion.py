import copy
import json
import math
import unittest
from datetime import date

from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import mercado
from inversor.aplicacion import planes as app_planes
from inversor.config.carga import config, planes_config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.planes import armado as planes_armado
from inversor.dominio.planes import validacion
from inversor.dominio.planes.historia import Historia
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.nucleo.fechas import hoy as hoy_actual

from tests import base_de_prueba


def rapida():
    """La configuración real con la grilla gruesa y menos años de calentamiento, para que la prueba sea corta."""
    cfg = copy.deepcopy(planes_config())
    cfg["grilla"] = {"paso_grueso": 20, "paso_fino": 10, "vueltas_max": 1, "puntos_frontera_max": 100}
    cfg["inicio_validacion_anios_despues"] = 3
    return cfg


def fila(realizado, referencia=0.0, var=0.05, i=0):
    return {
        "perfil": "alto",
        "w": (100,),
        "fecha": date(2020, 1, 1 + i % 28),
        "realizado": realizado,
        "referencia": referencia,
        "var": var,
        "esperado": 0.01,
        "cvar": 0.08,
        "p10": -0.03,
        "p90": 0.05,
        "bonos_reales": False,
    }


class Criterios(unittest.TestCase):
    def test_kupiec_a_mano(self):
        self.assertAlmostEqual(validacion.kupiec(1, 20), 0)
        self.assertAlmostEqual(validacion.kupiec(0, 28), -2 * 28 * math.log(0.95))
        self.assertTrue(validacion.pasa_kupiec(0, 100))  # de menos es prudente
        self.assertTrue(validacion.pasa_kupiec(3, 28))
        self.assertFalse(validacion.pasa_kupiec(6, 28))

    def test_un_plan_que_cumple_todo_queda_aprobado(self):
        filas = [fila(0.02 if i % 10 else (-0.04 if i % 20 else 0.06), i=i) for i in range(90)]
        r = validacion.resumir(filas, "alto", 3, 60)
        self.assertEqual((r["decisiones"], r["independientes"], r["factor"]), (90, 30, 1.0))
        self.assertTrue(r["pasa_valor"])
        self.assertAlmostEqual(r["cobertura"], 0.9, delta=0.07)

    def test_si_las_perdidas_superan_lo_previsto_se_agrandan_los_escenarios(self):
        filas = [fila(-0.09 if i % 4 == 0 else 0.01, var=0.05, i=i) for i in range(120)]
        r = validacion.resumir(filas, "alto", 3, 60)
        # VaR 5% con E 1%: con factor f el límite es f·6% − 1%; recién f = 1,7 cubre el 9% de pérdida.
        self.assertEqual(r["factor"], 1.7)
        self.assertFalse(r["pasa_riesgo"])
        self.assertTrue(any("agrandan" in a for a in r["avisos"]))

    def test_si_no_le_gana_a_la_referencia_se_apagan_las_inclinaciones(self):
        r = validacion.resumir([fila(0.0, referencia=0.01, i=i) for i in range(90)], "alto", 3, 60)
        self.assertEqual(r["estado"], "inclinaciones_apagadas")

    def test_pocas_ventanas_independientes_es_evidencia_debil(self):
        r = validacion.resumir([fila(0.02, i=i) for i in range(48)], "alto", 6, 60)
        self.assertEqual(r["estado"], "evidencia_debil")

    def test_sin_historia_queda_sin_validar(self):
        self.assertEqual(validacion.resumir([fila(0.02)], "alto", 3, 60)["estado"], "sin_validar")


class SinVerElFuturo(unittest.TestCase):
    def _historia(self, base, perfil, cfg):
        repo = RepositorioSQLite(base)
        hoy = hoy_actual()
        universo = config("universo")
        datos_bonos = config("bonos")
        liq = liquidacion(hoy, datos_bonos["feriados_fijos"])
        analizados = mercado.bonos(repo, liq, hoy=hoy)[0]
        return Historia(perfil, cfg, hoy, universo, datos_bonos, analizados, repo.leer_serie)

    def test_datos_envenenados_despues_de_t_no_cambian_ninguna_decision(self):
        cfg, perfil = rapida(), cargar_perfil()
        base = base_de_prueba.crear()
        todas = validacion.decisiones_desde_historia(self._historia(base, perfil, cfg), perfil, cfg, 3)
        self.assertGreater(len(todas), 10)
        corte = todas[len(todas) // 2]["fecha"]
        base.execute(
            "UPDATE series SET valor = valor * (1.5 + (rowid % 7) / 3.0) WHERE fecha > ?", (corte.isoformat(),)
        )
        otras = validacion.decisiones_desde_historia(self._historia(base, perfil, cfg), perfil, cfg, 3, hasta=corte)
        decidido = ("fecha", "perfil", "w", "tope", "esperado", "var", "cvar", "p10", "p90")
        antes = [{k: f.get(k) for k in decidido} for f in todas if f["fecha"] <= corte]
        despues = [{k: f.get(k) for k in decidido} for f in otras]
        self.assertEqual(despues, antes)
        # El veneno sí llega: lo que pasó después de las decisiones cambia.
        envenenadas = validacion.decisiones_desde_historia(self._historia(base, perfil, cfg), perfil, cfg, 3)
        self.assertNotEqual([f.get("realizado") for f in envenenadas], [f.get("realizado") for f in todas])


class Completa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.cfg = base_de_prueba.crear(), rapida()
        cls.repo = RepositorioSQLite(cls.base)
        cls.v = app_planes.validar_ahora(cls.repo, cfg=cls.cfg, log=lambda *a: None)

    def test_un_resultado_por_perfil_y_plazo(self):
        self.assertEqual(
            {(r["perfil"], r["horizonte"]) for r in self.v["resultados"]},
            {("moderado", 3), ("moderado", 6), ("alto", 3), ("alto", 6)},
        )
        self.assertIn(self.v["estado"], ("aprobado", "evidencia_debil", "inclinaciones_apagadas", "sin_validar"))
        self.assertEqual(set(self.v["reglas"]), {"3", "6"})
        json.dumps(self.v)

    def test_cambiar_un_parametro_obliga_a_repetirla(self):
        otra = copy.deepcopy(self.cfg)
        otra["peso_estres_pct"] = 6
        self.assertNotEqual(validacion.parametros(cargar_perfil(), otra), self.v["parametros"])

    def test_el_plan_muestra_los_avisos_de_su_prueba_y_aplica_el_factor(self):
        v = copy.deepcopy(self.v)
        v["estado"] = "inclinaciones_apagadas"
        v["factor"] = {"3": 2.0, "6": 1.0}
        for r in v["resultados"]:
            r["avisos"] = [f"aviso {r['perfil']} {r['horizonte']}"]
        p = cargar_perfil()
        dia = app_planes._dia(self.repo, p, self.cfg)
        con = planes_armado.generar(dia, p, self.cfg, validacion=v)
        sin = planes_armado.generar(dia, p, self.cfg)
        plan = next(x for x in con["planes"] if x["perfil"] == "alto" and x["horizonte"] == 3)
        self.assertIn("aviso alto 3", plan["avisos"])
        self.assertNotIn("aviso alto 6", plan["avisos"])

        def amplitud(r, h):
            return max(f[0] for f in r["paquete"]["escenarios"][h]["R"]) - min(
                f[0] for f in r["paquete"]["escenarios"][h]["R"]
            )

        self.assertGreater(amplitud(con, "3"), 1.5 * amplitud(sin, "3"))
        self.assertAlmostEqual(amplitud(con, "6"), amplitud(sin, "6"))


class Inclinaciones(unittest.TestCase):
    def test_solo_con_regla_aprobada_y_nunca_mas_del_tope(self):
        dia = app_planes._dia(RepositorioSQLite(base_de_prueba.crear()), cargar_perfil(), planes_config())
        dentro, _ = dia.instrumentos(6)
        apagada = {"reglas": {"6": {"tendencia": {"aprobada": False, "exceso_anual": 0.5}}}}
        self.assertEqual(planes_armado.inclinaciones(dia, dentro, 6, apagada), {})
        prendida = {"reglas": {"6": {"tendencia": {"aprobada": True, "exceso_anual": 0.5}}}}
        valores = planes_armado.inclinaciones(dia, dentro, 6, prendida)
        self.assertIn("SPY", valores)
        self.assertTrue(all(abs(v) <= 0.01 + 1e-12 for v in valores.values()))
        self.assertEqual(planes_armado.inclinaciones(dia, dentro, 6, {**prendida, "inclinaciones_apagadas": True}), {})


if __name__ == "__main__":
    unittest.main()
