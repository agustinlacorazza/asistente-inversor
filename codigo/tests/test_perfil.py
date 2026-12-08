"""Perfil del usuario: carga, validación y uso. Sin red."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from inversor import comun


class Aislamiento(unittest.TestCase):
    def test_las_pruebas_no_tocan_los_datos_del_usuario(self):
        for carpeta in (comun.DATOS, comun.INFORMES):
            self.assertFalse(carpeta.resolve().is_relative_to(comun.SOFTWARE.resolve()), carpeta)


class ConCarpetaPropia(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(carpeta.cleanup)
        self.datos = Path(carpeta.name)
        parche = mock.patch.object(comun, "DATOS", self.datos)
        parche.start()
        self.addCleanup(parche.stop)

    def guardar(self, contenido, codificacion="utf-8"):
        texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
        (self.datos / "perfil_usuario.json").write_text(texto, encoding=codificacion)


class Carga(ConCarpetaPropia):
    def test_sin_archivo_propio_se_usa_el_ejemplo(self):
        self.assertEqual(comun.perfil(), comun.config("perfil"))
        self.assertTrue(comun.perfil()["es_ejemplo"])

    def test_lo_propio_se_superpone_y_deja_de_ser_ejemplo(self):
        self.guardar({"aporte_mensual_ars": 750000, "limites": {"min_liquidez": 10}})
        perfil = comun.perfil()
        self.assertEqual(perfil["aporte_mensual_ars"], 750000)
        self.assertEqual(perfil["limites"]["min_liquidez"], 10)
        self.assertEqual(perfil["limites"]["max_por_instrumento"], 20)  # lo no cambiado se conserva
        self.assertFalse(perfil["es_ejemplo"])

    def test_los_instrumentos_de_una_clase_se_reemplazan(self):
        self.guardar({"vehiculos": {"mercado_amplio": {"SPY": 35}}})
        vehiculos = comun.perfil()["vehiculos"]
        self.assertEqual(vehiculos["mercado_amplio"], {"SPY": 35})
        self.assertEqual(vehiculos["energia"], {"XLE": 5})

    def test_acepta_un_archivo_guardado_con_el_bloc_de_notas(self):
        self.guardar({"aporte_mensual_ars": 1}, "utf-8-sig")
        self.assertEqual(comun.perfil()["aporte_mensual_ars"], 1)

    def test_un_archivo_roto_no_se_ignora_en_silencio(self):
        for roto in ("{mal", "[1, 2]"):
            self.guardar(roto)
            with self.assertRaisesRegex(ValueError, "perfil"):
                comun.perfil()


class Validacion(unittest.TestCase):
    def errores(self, **cambios):
        from inversor.perfil import validar
        datos = comun.config("perfil")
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
        from inversor.perfil import validar
        for cambios in ({"asignacion": []}, {"vehiculos": "x"}, {"limites": None}):
            self.assertTrue(self.errores(**cambios), cambios)
        self.assertTrue(self.errores(vehiculos={"energia": {"XLE": "cinco"}}))
        self.assertTrue(validar(None))


if __name__ == "__main__":
    unittest.main()
