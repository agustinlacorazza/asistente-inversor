"""Perfil del usuario: carga, validación y uso. Sin red."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from inversor.api import dependencias as deps
from inversor.config import carga as config_carga
from inversor.config.validacion import validar_perfil as validar
from inversor.nucleo import rutas

from tests import base_de_prueba


class Aislamiento(unittest.TestCase):
    def test_las_pruebas_no_tocan_los_datos_del_usuario(self):
        for carpeta in (rutas.DATOS, rutas.INFORMES):
            self.assertFalse(carpeta.resolve().is_relative_to(rutas.SOFTWARE.resolve()), carpeta)


class ConCarpetaPropia(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(carpeta.cleanup)
        self.datos = Path(carpeta.name)
        parche = mock.patch.object(rutas, "DATOS", self.datos)
        parche.start()
        self.addCleanup(parche.stop)

    def guardar(self, contenido, codificacion="utf-8"):
        texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
        (self.datos / "perfil_usuario.json").write_text(texto, encoding=codificacion)


class Carga(ConCarpetaPropia):
    def test_sin_archivo_propio_se_usa_el_ejemplo(self):
        self.assertEqual(config_carga.perfil(), config_carga.config("perfil"))
        self.assertTrue(config_carga.perfil()["es_ejemplo"])

    def test_lo_propio_se_superpone_y_deja_de_ser_ejemplo(self):
        self.guardar({"aporte_mensual_ars": 750000, "limites": {"min_liquidez": 10}})
        perfil = config_carga.perfil()
        self.assertEqual(perfil["aporte_mensual_ars"], 750000)
        self.assertEqual(perfil["limites"]["min_liquidez"], 10)
        self.assertEqual(perfil["limites"]["max_por_instrumento"], 20)
        self.assertFalse(perfil["es_ejemplo"])

    def test_los_instrumentos_de_una_clase_se_reemplazan(self):
        self.guardar({"vehiculos": {"mercado_amplio": {"SPY": 35}}})
        vehiculos = config_carga.perfil()["vehiculos"]
        self.assertEqual(vehiculos["mercado_amplio"], {"SPY": 35})
        self.assertEqual(vehiculos["energia"], {"XLE": 5})

    def test_acepta_un_archivo_guardado_con_el_bloc_de_notas(self):
        self.guardar({"aporte_mensual_ars": 1}, "utf-8-sig")
        self.assertEqual(config_carga.perfil()["aporte_mensual_ars"], 1)

    def test_un_archivo_roto_no_se_ignora_en_silencio(self):
        for roto in ("{mal", "[1, 2]"):
            self.guardar(roto)
            with self.assertRaisesRegex(ValueError, "perfil"):
                config_carga.perfil()


class Validacion(unittest.TestCase):
    def errores(self, **cambios):
        datos = config_carga.config("perfil")
        for clave, valor in cambios.items():
            datos[clave] = {**datos[clave], **valor} if isinstance(valor, dict) else valor
        return " ".join(validar(datos))

    def test_el_perfil_de_ejemplo_es_valido(self):
        self.assertEqual(self.errores(), "")

    def test_el_reparto_tiene_que_sumar_100(self):
        self.assertIn("sumar 100", self.errores(asignacion={"pesos": 25}))

    def test_los_instrumentos_tienen_que_sumar_su_clase(self):
        self.assertIn("Energía", self.errores(vehiculos={"energia": {"XLE": 8}}))

    def test_un_ticker_tiene_que_estar_en_el_universo_y_en_una_sola_clase(self):
        self.assertIn("ZZZ", self.errores(vehiculos={"energia": {"ZZZ": 5}}))
        self.assertIn("más de una clase", self.errores(vehiculos={"energia": {"QQQ": 5}}))

    def test_los_limites_tienen_rangos_seguros(self):
        self.assertIn("max_deuda_tesoro_ar", self.errores(limites={"max_deuda_tesoro_ar": 90}))

    def test_el_aporte_tiene_que_ser_positivo(self):
        for aporte in (0, -5, "mucho", None, float("inf"), True):
            self.assertIn("aporte", self.errores(aporte_mensual_ars=aporte), aporte)

    def test_tipos_equivocados_dan_errores_y_no_excepciones(self):
        for cambios in ({"asignacion": []}, {"vehiculos": "x"}, {"limites": None}):
            self.assertTrue(self.errores(**cambios), cambios)
        self.assertTrue(self.errores(vehiculos={"energia": {"XLE": "cinco"}}))
        self.assertTrue(validar(None))


class Uso(ConCarpetaPropia):
    """La corrida completa respeta lo que cargó el usuario."""

    def correr(self, guardar=False):
        from inversor.adaptadores.base import RepositorioSQLite

        repo = RepositorioSQLite(base_de_prueba.crear())
        self.addCleanup(repo.cerrar)
        with mock.patch.object(rutas, "INFORMES", self.datos / "informes"):
            return repo, deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None, guardar=guardar)

    def test_la_corrida_usa_el_aporte_propio(self):
        self.guardar({"aporte_mensual_ars": 750000})
        _, informe = self.correr()
        self.assertEqual(informe["recomendacion"]["aporte"], 750000)
        self.assertFalse(informe["perfil"]["es_ejemplo"])
        total = sum(c["monto"] for c in informe["recomendacion"]["compras"]) + informe["recomendacion"]["sin_asignar"]
        self.assertAlmostEqual(total, 750000, delta=1)

    def test_un_perfil_invalido_no_genera_corrida(self):
        from inversor.adaptadores.base import RepositorioSQLite

        self.guardar({"asignacion": {"pesos": 90}})
        repo = RepositorioSQLite(base_de_prueba.crear())
        self.addCleanup(repo.cerrar)
        with self.assertRaisesRegex(ValueError, "sumar 100"):
            deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None)
        self.assertEqual(repo.conexion.execute("SELECT COUNT(*) FROM corridas").fetchone()[0], 0)

    def test_sin_acciones_la_corrida_funciona(self):
        self.guardar(
            {
                "asignacion": {
                    "mercado_amplio": 0,
                    "tecnologia_ia": 0,
                    "energia": 0,
                    "refugio": 0,
                    "bonos_usd": 50,
                    "pesos": 50,
                },
                "vehiculos": {"mercado_amplio": {}, "tecnologia_ia": {}, "energia": {}, "refugio": {}},
            }
        )
        _, informe = self.correr()
        filas = informe["recomendacion"]["filas"]
        self.assertAlmostEqual(sum(f["peso"] for f in filas), 100)
        self.assertEqual({f["clase"] for f in filas}, {"bonos_usd", "pesos"})
        self.assertTrue(informe["proyeccion"])

    def test_sin_bonos_no_aparecen_filas_en_cero(self):
        self.guardar(
            {
                "asignacion": {"mercado_amplio": 50, "bonos_usd": 0, "pesos": 30},
                "vehiculos": {"mercado_amplio": {"SPY": 20, "VEA": 20, "DIA": 10}},
            }
        )
        _, informe = self.correr()
        filas = informe["recomendacion"]["filas"]
        self.assertNotIn("bonos_usd", {f["clase"] for f in filas})
        self.assertTrue(all(f["peso"] > 0 for f in filas))

    def test_una_clase_vacia_no_rompe_las_proyecciones(self):
        self.guardar(
            {
                "asignacion": {"mercado_amplio": 40, "energia": 0},
                "vehiculos": {"energia": {}, "mercado_amplio": {"SPY": 20, "VEA": 20}},
            }
        )
        _, informe = self.correr()
        self.assertTrue(informe["proyeccion"])


if __name__ == "__main__":
    unittest.main()
