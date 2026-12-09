"""Reemplazo en caliente cuando la nueva versión encuentra una anterior abierta."""

import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from inversor.api import servidor
from inversor.escritorio import instancia
from inversor.escritorio import principal as escritorio
from inversor.nucleo.huella import huella_codigo

from tests.integracion.escritorio.test_escritorio import ConCarpetaPropia, servidor_falso


class Huella(unittest.TestCase):
    def test_cambia_cuando_cambia_el_codigo(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "uno.py"
            ruta.write_text("a = 1", encoding="utf-8")
            antes = huella_codigo(Path(carpeta))
            self.assertEqual(antes, huella_codigo(Path(carpeta)))
            ruta.write_text("a = 2", encoding="utf-8")
            self.assertNotEqual(antes, huella_codigo(Path(carpeta)))


def abierto(prueba, huella=None):
    """Un servidor de verdad; con `huella`, como si hubiera arrancado con otro código."""
    activo = servidor.servir(puerto=0, abrir_navegador=False)
    prueba.addCleanup(activo.apagar)
    activo.huella = huella or escritorio.huella_actual("desarrollo")
    return activo


def cerrar(activo, token_control=None):
    return instancia.pedir(
        activo.server_address[1],
        "POST",
        "/api/v1/app/cierre",
        {},
        espera=5,
        token_control=activo.token_control if token_control is None else token_control,
    )


def esperar_fin(hilo):
    hilo.join(10)
    return not hilo.is_alive()


class Servidor(ConCarpetaPropia):
    def test_dice_con_que_codigo_arranco(self):
        activo = abierto(self)
        puerto = activo.server_address[1]
        self.assertEqual(instancia.salud(puerto)["huella"], huella_codigo())

    def test_se_cierra_cuando_se_lo_piden_con_el_token(self):
        activo = abierto(self)
        self.assertEqual(cerrar(activo, "otro")[0], 403)
        self.assertTrue(activo.hilo.is_alive())
        self.assertEqual(cerrar(activo), (200, {"cerrando": True}))
        self.assertTrue(esperar_fin(activo.hilo))

    def test_no_se_cierra_mientras_genera(self):
        activo = abierto(self)
        with mock.patch.dict(servidor.PROGRESO, {"corriendo": True}):
            self.assertEqual(cerrar(activo), (409, {"cerrando": False}))
        self.assertTrue(activo.hilo.is_alive())


class Reemplazo(ConCarpetaPropia):
    def abrir(self, **kw):
        urls, avisos = [], []
        escritorio.abrir(
            ejecutar_ui=urls.append,
            aviso=avisos.append,
            puerto=0,
            plazo_ocupado=kw.pop("plazo_ocupado", 0.05),
            modo_app="desarrollo",
            **kw,
        )
        return urls, avisos

    def test_cierra_el_viejo_y_abre_el_nuevo_en_el_mismo_puerto(self):
        viejo = abierto(self, huella="vieja")
        self.anotar_instancia(viejo.server_address[1], token_control=viejo.token_control, huella="vieja")
        urls, avisos = self.abrir()
        self.assertFalse(viejo.hilo.is_alive())
        self.assertTrue(urls[0].startswith(f"{viejo.direccion}/#k="))
        self.assertEqual(avisos, [])

    def test_con_la_misma_version_no_cierra_nada(self):
        igual = abierto(self)
        self.anotar_instancia(igual.server_address[1], token_control=igual.token_control)
        with mock.patch.object(servidor, "servir") as servir:
            urls, avisos = self.abrir()
        servir.assert_not_called()
        self.assertTrue(igual.hilo.is_alive())
        self.assertTrue(urls[0].startswith(f"{igual.direccion}/#k="))
        self.assertEqual(avisos, [])

    def test_si_el_viejo_esta_generando_lo_deja_y_avisa(self):
        viejo = abierto(self, huella="vieja")
        self.anotar_instancia(viejo.server_address[1], token_control=viejo.token_control, huella="vieja")
        with mock.patch.dict(servidor.PROGRESO, {"corriendo": True}), mock.patch.object(servidor, "servir") as servir:
            urls, avisos = self.abrir()
        servir.assert_not_called()
        self.assertTrue(viejo.hilo.is_alive())
        self.assertTrue(urls[0].startswith(f"{viejo.direccion}/#k="))
        self.assertIn("generándose", avisos[0])

    def test_si_el_viejo_no_sabe_cerrarse_avisa(self):
        puerto = servidor_falso(self, b'{"app": "inversor", "token": "x"}')  # sin huella ni /api/v1/app/cierre
        self.anotar_instancia(puerto)
        with mock.patch.object(servidor, "servir") as servir:
            urls, avisos = self.abrir()
        servir.assert_not_called()
        self.assertEqual(urls, [f"http://127.0.0.1:{puerto}"])
        self.assertIn("versión anterior", avisos[0])

    def test_la_aplicacion_termina_si_la_cierran_desde_afuera(self):
        urls = []
        hilo = threading.Thread(
            daemon=True,
            target=escritorio.abrir,
            kwargs=dict(ejecutar_ui=urls.append, esperar_cierre=True, puerto=0, modo_app="desarrollo"),
        )
        hilo.start()
        limite = time.monotonic() + 10
        while not urls and time.monotonic() < limite:
            time.sleep(0.02)
        anotada = json.loads((self.local / "instancia.json").read_text(encoding="utf-8"))
        puerto = anotada["puerto"]
        token_control = anotada["token_control"]
        self.assertEqual(
            instancia.pedir(puerto, "POST", "/api/v1/app/cierre", {}, espera=5, token_control=token_control)[0],
            200,
        )
        self.assertTrue(esperar_fin(hilo))
        self.assertFalse((self.local / "instancia.json").exists())
