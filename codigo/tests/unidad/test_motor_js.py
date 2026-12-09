"""Paridad y consistencia del motor de planes desde Python (`dominio.planes` y `aplicacion.planes`)."""

import random
import unittest

from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import planes as app_planes
from inversor.dominio.planes import calculo as planes
from inversor.dominio.planes import planificador
from inversor.dominio.riesgo.escenarios import CLASES

from tests import base_de_prueba


def casos(paquete):
    """Estados variados con cálculo determinista en Python."""
    azar = random.Random(3)
    salida = []

    def agregar(plan, horizonte, monto, **extra):
        r = planes.calcular(paquete, plan, horizonte, monto, **extra)
        r.pop("manual")
        estado = {"plan": plan, "horizonte": horizonte, "monto_ars": monto, **extra}
        salida.append({"estado": estado, "esperado": r})

    for monto in (50, 12345.67, 500_000, 9_000_000_000):
        agregar("largo", 12, monto)
        for plan in ("moderado", "alto"):
            for h in (3, 6):
                agregar(plan, h, monto)
    for plan in ("moderado", "alto"):
        for h in (3, 6):
            topes = paquete["topes"][plan][str(h)]
            for _ in range(6):
                if topes["minimo"] is not None and topes["minimo"] <= topes["maximo"]:
                    agregar(plan, h, 1_000_000, tope=azar.uniform(topes["minimo"], topes["maximo"]))
            agregar(plan, h, 1_000_000, tope=-1.0)
            for _ in range(8):
                cortes = sorted(azar.randrange(0, 101, 5) for _ in range(len(CLASES) - 1))
                pesos = [b - a for a, b in zip([0] + cortes, cortes + [100])]
                agregar(plan, h, azar.uniform(1e4, 1e8), manual=dict(zip(CLASES, pesos)))
    return salida


class MotorPlanes(unittest.TestCase):
    def test_calculo_planes_determinista_y_seguimientos(self):
        paquete = app_planes.preparar(RepositorioSQLite(base_de_prueba.crear()))["paquete"]
        lista = casos(paquete)
        self.assertGreater(len(lista), 60)
        for item in lista:
            est = item["estado"]
            nuevo = planes.calcular(
                paquete,
                est["plan"],
                est["horizonte"],
                est["monto_ars"],
                tope=est.get("tope"),
                manual=est.get("manual"),
            )
            nuevo.pop("manual")
            self.assertEqual(nuevo, item["esperado"])

        for plan, h in [("largo", 12), ("moderado", 3), ("moderado", 6), ("alto", 3), ("alto", 6)]:
            r = planes.calcular(paquete, plan, h, 1_000_000)
            if r["posiciones"]:
                seg = planes.seguimiento_de(paquete, h, r["posiciones"], r["metricas"])
                self.assertIn("disparadores", seg)

    def test_las_clases_y_los_nombres_estan_completos(self):
        for c in CLASES:
            self.assertIn(c, planificador.NOMBRES)


if __name__ == "__main__":
    unittest.main()
