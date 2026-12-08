"""El motor del panel (`software/web/motor.js`) tiene que dar lo mismo que Python."""

import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import planes as app_planes
from inversor.dominio.planes import calculo as planes
from inversor.dominio.planes import planificador
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.nucleo import rutas

from tests import base_de_prueba

NODE = shutil.which("node")
PRUEBA = rutas.WEB / "pruebas" / "motor.prueba.js"


def casos(paquete):
    """Estados variados con el resultado que da Python."""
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
            agregar(plan, h, 1_000_000, tope=-1.0)  # nada entra: sin plan
            for _ in range(8):  # ajustes a mano, válidos o no
                cortes = sorted(azar.randrange(0, 101, 5) for _ in range(len(CLASES) - 1))
                pesos = [b - a for a, b in zip([0] + cortes, cortes + [100])]
                agregar(plan, h, azar.uniform(1e4, 1e8), manual=dict(zip(CLASES, pesos)))
    return salida


def seguimientos(paquete):
    """Calendario, qué tendría que pasar para perder y disparadores de cada plan."""
    salida = []
    for plan, h in [("largo", 12), ("moderado", 3), ("moderado", 6), ("alto", 3), ("alto", 6)]:
        r = planes.calcular(paquete, plan, h, 1_000_000)
        if r["posiciones"]:
            salida.append(
                {
                    "horizonte": h,
                    "posiciones": r["posiciones"],
                    "metricas": r["metricas"],
                    "esperado": planes.seguimiento_de(paquete, h, r["posiciones"], r["metricas"]),
                }
            )
    return salida


@unittest.skipUnless(NODE, "node no está instalado: no se prueba el motor del panel")
class Motor(unittest.TestCase):
    def test_paridad_con_python(self):
        paquete = app_planes.preparar(RepositorioSQLite(base_de_prueba.crear()))["paquete"]
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "casos.json"
            datos = {"paquete": paquete, "casos": casos(paquete), "seguimientos": seguimientos(paquete)}
            archivo.write_text(json.dumps(datos), encoding="utf-8")
            r = subprocess.run(
                [NODE, str(PRUEBA), str(archivo)], capture_output=True, text=True, encoding="utf-8", timeout=120
            )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr[-4000:])

    def test_las_clases_y_los_nombres_son_los_mismos(self):
        codigo = "const M=require(process.argv[1]); process.stdout.write(JSON.stringify([M.CLASES, M.NOMBRES]))"
        r = subprocess.run(
            [NODE, "-e", codigo, str(rutas.WEB / "motor.js")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        clases, nombres = json.loads(r.stdout)
        self.assertEqual(clases, list(CLASES))
        self.assertEqual(nombres, planificador.NOMBRES)


if __name__ == "__main__":
    unittest.main()
