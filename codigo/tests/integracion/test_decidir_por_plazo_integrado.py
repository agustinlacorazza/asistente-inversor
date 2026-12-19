"""G23 integrado: el contexto de «Decidir hoy» sale de un paquete real generado sobre la base sintética de prueba.

Sin red ni IA. Comprueba, con el pipeline completo (corrida mensual + planes), lo que `test_g23_decidir_por_plazo.py`
comprueba con el paquete inventado: `pesos_clase` es el reparto de «Planes» para cada clave, la aprobación recalcula con
esa misma clave y las clases que el perfil no tiene (cripto, acciones argentinas) no se pierden en liquidez.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite
from inversor.api import dependencias as deps
from inversor.aplicacion.aprobacion_decision import evaluar_y_comparar_aprobacion
from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import calcular
from inversor.dominio.planes.decision import CLAVES_DECISION
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.nucleo import rutas

from tests import base_de_prueba


class DecidirPorPlazoIntegrado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        raiz = Path(cls.carpeta.name)
        cls.parches = [
            mock.patch.object(rutas, "DATOS", raiz / "datos"),
            mock.patch.object(rutas, "INFORMES", raiz / "informes"),
        ]
        for p in cls.parches:
            p.start()
        base = base_de_prueba.crear(raiz / "datos" / "inversor.db")
        deps.correr_mensual(RepositorioSQLite(base), actualizar_datos=False, log=lambda _: None)
        base.close()
        repo = RepositorioSQLite.abrir(raiz / "datos" / "inversor.db")
        cls.ctx = deps.obtener_contexto_decision(repo)
        cls.paquete = repo.leer_paquete(cls.ctx["corrida_id"])["paquete"]
        repo.cerrar()

    @classmethod
    def tearDownClass(cls):
        for p in cls.parches:
            p.stop()
        cls.carpeta.cleanup()

    def test_el_contexto_trae_las_cinco_claves_con_su_plazo(self):
        self.assertEqual(tuple(self.ctx["planes"]), tuple(CLAVES_DECISION))
        for clave, (plan, meses) in CLAVES_DECISION.items():
            entrada = self.ctx["planes"][clave]
            self.assertEqual((entrada["plan"], entrada["meses"]), (plan, meses))
            self.assertEqual(entrada["procedencia"]["plazo_meses"], meses)
            self.assertEqual(entrada["dentro_de_clase"], self.paquete["dentro_de_clase"][plan][str(meses)])

    def test_pesos_clase_es_el_reparto_que_muestra_planes_para_cada_clave(self):
        for clave, (plan, meses) in CLAVES_DECISION.items():
            entrada = self.ctx["planes"][clave]
            w = entrada["pesos_clase"]
            self.assertAlmostEqual(sum(w), 100, places=6, msg=clave)
            resultado = calcular(self.paquete, plan, meses, 1_000_000)
            if resultado["estado"] == "sin_plan":
                self.assertFalse(entrada["justificado"], clave)  # refugio: Planes no compra nada
                self.assertTrue(entrada["motivo"], clave)
                self.assertEqual(sum(w[: CLASES.index("pesos")]), 0, clave)  # sin renta variable ni bonos
                continue
            self.assertTrue(entrada["justificado"], clave)
            for c, esperado in zip(CLASES, w, strict=True):
                self.assertAlmostEqual(resultado["clases"].get(c, 0), esperado, places=6, msg=(clave, c))

    def test_ningun_plan_de_plazo_justificado_viola_los_limites_ni_el_piso(self):
        for clave in ("moderado_3", "moderado_6", "alto_3", "alto_6"):
            entrada = self.ctx["planes"][clave]
            self.assertEqual(pl.cumple(entrada["pesos_clase"], entrada["limites"]), [], clave)
            self.assertIsNotNone(entrada["piso"], clave)
            self.assertGreaterEqual(entrada["piso"], 0, clave)

    def test_los_precios_de_los_instrumentos_del_plan_estan_en_el_contexto(self):
        for clave in CLAVES_DECISION:
            for clase, partes in self.ctx["planes"][clave]["dentro_de_clase"].items():
                if clase == "liquidez":
                    continue
                for ticker in partes:
                    self.assertIn(ticker.upper(), self.ctx["precios"], (clave, ticker))

    def test_la_aprobacion_recalcula_con_la_misma_clave_y_el_riesgo_es_el_de_su_plazo(self):
        for clave in CLAVES_DECISION:
            entrada = {"aporte_ars": "1000000", "horizonte": clave, "modo": "aislado", "ajustes": []}
            _, oficial = evaluar_y_comparar_aprobacion(self.ctx, (), entrada, {})
            self.assertEqual(oficial["horizonte"], clave)
            self.assertEqual(oficial["justificado"], self.ctx["planes"][clave]["justificado"])
            pesos = oficial["pesos_por_clase"]
            for a, b in zip(pesos, self.ctx["planes"][clave]["pesos_clase"], strict=True):
                if clave != "largo":
                    self.assertAlmostEqual(a, b, delta=0.01, msg=clave)
            self.assertIsNotNone(oficial["riesgo"], clave)
            if clave != "largo" and self.ctx["planes"][clave]["justificado"]:
                self.assertEqual(oficial["infracciones"], [], clave)


if __name__ == "__main__":
    unittest.main()
