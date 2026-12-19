"""«Aprobar» en Decidir hoy crea el plan que se sigue en «Mi plan» (un plan vigente por plazo)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite
from inversor.api import dependencias as deps
from inversor.aplicacion import planes as gestion_planes
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.nucleo import rutas

from tests import base_de_prueba


def _pesos(plan):
    """El reparto de un plan como lo trae la aprobación: una lista en el orden de CLASES, en puntos porcentuales."""
    return [plan["clases"].get(c, 0) for c in CLASES]


class AprobarSigueElPlan(unittest.TestCase):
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
        cls.informe = deps.correr_mensual(RepositorioSQLite(base), actualizar_datos=False, log=lambda _: None)
        base.close()
        cls.ruta = raiz / "datos" / "inversor.db"

    @classmethod
    def tearDownClass(cls):
        for p in cls.parches:
            p.stop()
        cls.carpeta.cleanup()

    def setUp(self):
        self.repo = RepositorioSQLite.abrir(self.ruta)
        self.corrida = self.repo.ultima_corrida()["corrida"]
        self.moderado = next(
            p for p in self.informe["planes"]["planes"] if p["perfil"] == "moderado" and p["horizonte"] == 6
        )

    def tearDown(self):
        self.repo.cerrar()

    def aprobar(self, horizonte="moderado_6", aporte="500000", pesos=None, corrida=None):
        entrada = {"horizonte": horizonte, "aporte_ars": aporte}
        resultado = {"pesos_por_clase": pesos if pesos is not None else _pesos(self.moderado)}
        return gestion_planes.seguir_aprobada(
            self.repo, self.corrida if corrida is None else corrida, entrada, resultado
        )

    def seguidos(self):
        return self.repo.planes_seguidos()

    def test_aprobar_crea_un_plan_seguido_con_el_monto_y_el_plazo_de_la_decision(self):
        antes = len(self.seguidos())
        plan, motivo = self.aprobar()
        self.assertEqual(motivo, "")
        self.assertIsNotNone(plan)
        seguidos = self.seguidos()
        self.assertEqual(len(seguidos), antes + 1)
        creado = next(s for s in seguidos if s["id"] == plan["id"])
        self.assertEqual((creado["horizonte"], creado["monto"]), (6, 500000))
        self.assertNotEqual(creado["origen"], "sistema")

    def test_el_plan_seguido_es_el_reparto_que_se_aprobo_no_otro(self):
        plan, _ = self.aprobar()
        for clase, peso in self.moderado["clases"].items():
            self.assertAlmostEqual(plan["clases"].get(clase, 0), peso, places=6)

    def test_aprobar_otro_del_mismo_plazo_cierra_el_anterior_y_no_borra_nada(self):
        primero, _ = self.aprobar(aporte="300000")
        segundo, _ = self.aprobar(aporte="700000")
        ids = [s["id"] for s in self.seguidos() if s["horizonte"] == 6]
        self.assertEqual(ids, [segundo["id"]])
        existe = self.repo.conexion.execute("SELECT COUNT(*) FROM planes WHERE id=?", (primero["id"],)).fetchone()[0]
        self.assertEqual(existe, 1)

    def test_el_plazo_de_3_meses_se_sigue_a_3_meses_y_no_a_6(self):
        moderado_3 = next(
            p for p in self.informe["planes"]["planes"] if p["perfil"] == "moderado" and p["horizonte"] == 3
        )
        if moderado_3["estado"] == "sin_plan":
            self.skipTest("Con los datos de prueba el moderado a 3 meses no tiene plan.")
        plan, motivo = self.aprobar(horizonte="moderado_3", pesos=_pesos(moderado_3))
        self.assertEqual(motivo, "")
        self.assertEqual((plan["plan"], plan["horizonte"]), ("moderado", 3))

    def test_un_reparto_de_refugio_no_se_sigue_como_plan(self):
        antes = len(self.seguidos())
        entrada = {"horizonte": "moderado_3", "aporte_ars": "500000"}
        resultado = {"pesos_por_clase": [0] * 7 + [20, 0, 80], "justificado": False}
        plan, motivo = gestion_planes.seguir_aprobada(self.repo, self.corrida, entrada, resultado)
        self.assertIsNone(plan)
        self.assertIn("no está justificado", motivo)
        self.assertEqual(len(self.seguidos()), antes)

    def test_el_largo_plazo_se_sigue_a_12_meses(self):
        plan, motivo = self.aprobar(horizonte="largo", pesos=self._largo())
        self.assertEqual(motivo, "")
        self.assertEqual(plan["horizonte"], 12)

    def _largo(self):
        paquete = self.repo.leer_paquete(self.corrida)["paquete"]
        return list(paquete["largo"])

    def test_un_reparto_que_rompe_los_limites_no_se_sigue_y_dice_por_que(self):
        antes = len(self.seguidos())
        todo_en_cripto = [100 if c == "cripto" else 0 for c in CLASES]
        plan, motivo = self.aprobar(pesos=todo_en_cripto)
        self.assertIsNone(plan)
        self.assertTrue(motivo)
        self.assertEqual(len(self.seguidos()), antes)

    def test_sin_paquete_de_planes_para_esa_corrida_no_falla_y_lo_dice(self):
        plan, motivo = self.aprobar(corrida=999999)
        self.assertIsNone(plan)
        self.assertTrue(motivo)

    def test_un_aporte_en_cero_no_crea_plan(self):
        plan, motivo = self.aprobar(aporte="0")
        self.assertIsNone(plan)
        self.assertTrue(motivo)

    def test_un_horizonte_que_no_es_un_plan_no_crea_nada_ni_molesta(self):
        antes = len(self.seguidos())
        plan, motivo = self.aprobar(horizonte="otro")
        self.assertIsNone(plan)
        self.assertEqual(motivo, "")
        self.assertEqual(len(self.seguidos()), antes)


if __name__ == "__main__":
    unittest.main()
