"""Corrida completa y servidor, con datos inventados y carpetas temporales."""
import http.client
import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from inversor import comun, db, ingesta, pipeline, servidor

from . import base_de_prueba


class Sistema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        raiz = Path(cls.carpeta.name)
        cls.parches = [mock.patch.object(comun, "DATOS", raiz / "datos"),
                       mock.patch.object(comun, "INFORMES", raiz / "informes")]
        for p in cls.parches:
            p.start()
        base = base_de_prueba.crear(raiz / "datos" / "inversor.db")
        cls.informe = pipeline.mensual(base, actualizar=False, log=lambda _: None)
        base.close()
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), servidor.Manejador)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()
        cls.puerto = cls.http.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        for p in cls.parches:
            p.stop()
        cls.carpeta.cleanup()

    def pedir(self, metodo, ruta, cuerpo=None, cabeceras=None):
        conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=30)
        cabeceras = {"Content-Type": "application/json", **(cabeceras or {})} if metodo == "POST" else (cabeceras or {})
        conexion.request(metodo, ruta, json.dumps(cuerpo) if cuerpo is not None else None, cabeceras)
        r = conexion.getresponse()
        datos = r.read()
        conexion.close()
        return r.status, datos

    def test_el_informe_queda_completo_y_guardado(self):
        self.assertIn(self.informe["estado"], ("ok", "parcial"))
        self.assertTrue(self.informe["recomendacion"]["filas"])
        for extension in ("md", "html", "json"):
            self.assertTrue((comun.INFORMES / f"{self.informe['archivos']}.{extension}").is_file())
        json.dumps(self.informe)

    def test_estado_simulacion_y_aprobacion(self):
        codigo, datos = self.pedir("GET", "/api/estado")
        self.assertEqual(codigo, 200)
        informe = json.loads(datos)["informe"]
        self.assertTrue(informe["historial"])
        codigo, datos = self.pedir("POST", "/api/simular", {"aporte": 300, "anios": 3, "pesos": {"mercado_amplio": 100}})
        self.assertEqual(codigo, 200, datos)
        self.assertEqual(len(json.loads(datos)["p50"]), 37)
        codigo, datos = self.pedir("POST", "/api/aprobar", {"corrida": informe["corrida"]})
        self.assertTrue(json.loads(datos)["aprobada"])

    def test_pedidos_invalidos(self):
        self.assertEqual(self.pedir("POST", "/api/simular", {"pesos": {}})[0], 400)
        self.assertEqual(self.pedir("GET", "/..%2f..%2fcodigo%2fconfig%2fperfil.json")[0], 404)
        self.assertEqual(self.pedir("GET", "/api/estado", cabeceras={"Host": "otro.example"})[0], 403)
        self.assertEqual(self.pedir("POST", "/api/actualizar", {}, {"Origin": "https://otro.example"})[0], 403)
        self.assertEqual(self.pedir("POST", "/api/actualizar", {}, {"Content-Type": "text/plain"})[0], 403)

    def test_sin_precios_de_bonos_no_hay_recomendacion(self):
        base = base_de_prueba.crear()
        base.execute("DELETE FROM fotos WHERE nombre='arg_bonds'")
        informe = pipeline.mensual(base, actualizar=False, log=lambda _: None, guardar=False)
        self.assertEqual(informe["estado"], "sin_recomendacion")
        self.assertEqual(informe["recomendacion"]["filas"], [])
        self.assertTrue(ingesta.chequeos(base)[0])

    def test_nunca_se_pisan_corridas(self):
        base = base_de_prueba.crear()
        db.guardar_corrida(base, {"fecha": "2026-01-05", "estado": "ok"}, [("SPY", "x", 1.0, 100, "USD", 1000)])
        db.guardar_corrida(base, {"fecha": "2026-01-20", "estado": "ok"}, [("QQQ", "x", 1.0, 100, "USD", 1000)])
        self.assertEqual(base.execute("SELECT COUNT(*) FROM corridas").fetchone()[0], 2)
        self.assertEqual([f["ticker"] for f in db.recomendaciones_por_mes(base)["2026-01"]], ["QQQ"])


if __name__ == "__main__":
    unittest.main()
