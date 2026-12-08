"""Aplicación de escritorio: sin abrir ventanas ni depender de lo instalado."""
import json
import logging
import socket
import sqlite3
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from inversor import comun, db, escritorio, servidor

ENTORNO = {"ProgramFiles": r"C:\Program Files", "ProgramFiles(x86)": r"C:\Program Files (x86)",
           "LOCALAPPDATA": r"C:\Users\x\AppData\Local"}
EDGE = str(Path(r"C:\Program Files (x86)", "Microsoft", "Edge", "Application", "msedge.exe"))
CHROME = str(Path(r"C:\Program Files", "Google", "Chrome", "Application", "chrome.exe"))
CHROME_USUARIO = str(Path(r"C:\Users\x\AppData\Local", "Google", "Chrome", "Application", "chrome.exe"))


class Navegador(unittest.TestCase):
    def buscar(self, instalados, registro=None):
        return escritorio.buscar_navegador(ENTORNO, existe=lambda ruta: ruta in instalados,
                                           registro=lambda nombre: (registro or {}).get(nombre))

    def test_prefiere_edge(self):
        self.assertEqual(self.buscar({CHROME, EDGE}), EDGE)

    def test_si_no_hay_edge_usa_chrome(self):
        self.assertEqual(self.buscar({CHROME_USUARIO}), CHROME_USUARIO)

    def test_busca_en_el_registro_de_windows(self):
        raro = r"D:\Programas\msedge.exe"
        self.assertEqual(self.buscar({raro, CHROME}, {"msedge.exe": raro}), raro)

    def test_sin_ninguno_devuelve_nada(self):
        self.assertIsNone(self.buscar(set(), {"msedge.exe": r"D:\borrado\msedge.exe"}))


class ConCarpetaPropia(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(carpeta.cleanup)
        self.datos = Path(carpeta.name) / "datos"
        self.datos.mkdir()
        parche = mock.patch.object(comun, "DATOS", self.datos)
        parche.start()
        self.addCleanup(parche.stop)

    def anotar_instancia(self, puerto):
        (self.datos / "instancia.json").write_text(json.dumps({"puerto": puerto, "pid": 1}), encoding="utf-8")


def servidor_falso(prueba, respuesta):
    class Falso(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(respuesta)))
            self.end_headers()
            self.wfile.write(respuesta)

        def log_message(self, *args):
            pass

    falso = ThreadingHTTPServer(("127.0.0.1", 0), Falso)
    threading.Thread(target=falso.serve_forever, args=(0.05,), daemon=True).start()
    prueba.addCleanup(falso.server_close)
    prueba.addCleanup(falso.shutdown)
    return falso.server_address[1]


class VigiaFalso:
    """Dice que hay que apagar a la tercera revisión."""
    def __init__(self):
        self.revisiones = []

    def hay_que_apagar(self, ocupado=False, navegador_vivo=False):
        self.revisiones.append((ocupado, navegador_vivo))
        return len(self.revisiones) >= 3


class Instancia(ConCarpetaPropia):
    def test_reconoce_un_inversor_abierto(self):
        puerto = servidor_falso(self, b'{"app": "inversor"}')
        self.anotar_instancia(puerto)
        self.assertEqual(escritorio.instancia_activa(0), puerto)

    def test_ignora_otro_programa_en_ese_puerto(self):
        self.anotar_instancia(servidor_falso(self, b'{"app": "otra cosa"}'))
        self.assertIsNone(escritorio.instancia_activa(0))
        self.anotar_instancia(servidor_falso(self, b"<html>hola</html>"))
        self.assertIsNone(escritorio.instancia_activa(0))

    def test_sin_archivo_o_roto_no_hay_instancia(self):
        self.assertIsNone(escritorio.instancia_activa(0))
        (self.datos / "instancia.json").write_text("{", encoding="utf-8")
        self.assertIsNone(escritorio.instancia_activa(0))

    def test_encuentra_el_panel_abierto_desde_el_bat(self):
        puerto = servidor_falso(self, b'{"app": "inversor"}')
        self.assertEqual(escritorio.instancia_activa(puerto), puerto)

    def test_el_cerrojo_es_de_uno_solo(self):
        uno, otro = escritorio.Cerrojo(self.datos / "x.lock"), escritorio.Cerrojo(self.datos / "x.lock")
        self.assertTrue(uno.tomar())
        self.assertFalse(otro.tomar())
        uno.soltar()
        self.assertTrue(otro.tomar())
        otro.soltar()


class Abrir(ConCarpetaPropia):
    def test_primer_arranque_sirve_hasta_que_se_cierra_la_ventana(self):
        visto = {}

        def ventana(url):
            visto["url"] = url
            visto["instancia"] = json.loads((self.datos / "instancia.json").read_text(encoding="utf-8"))

        vigia = VigiaFalso()
        with mock.patch.object(servidor, "iniciar_corrida") as iniciar:
            escritorio.abrir(ventana=ventana, vigia=vigia, puerto=0, intervalo=0.01)
        puerto = visto["instancia"]["puerto"]
        self.assertEqual(visto["url"], f"http://127.0.0.1:{puerto}")
        self.assertEqual(len(vigia.revisiones), 3)
        iniciar.assert_not_called()
        self.assertFalse((self.datos / "instancia.json").exists())
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", puerto), timeout=2)
        self.assertTrue((self.datos / "inversor.db").is_file())  # la base se abre antes de mostrar la ventana

    def test_con_generar_arranca_la_corrida(self):
        with mock.patch.object(servidor, "iniciar_corrida") as iniciar:
            escritorio.abrir(generar=True, ventana=lambda url: None, vigia=VigiaFalso(), puerto=0, intervalo=0.01)
        iniciar.assert_called_once_with(False, True)

    def test_el_segundo_arranque_no_levanta_otro_servidor(self):
        abierto = servidor.servir(puerto=0, abrir_navegador=False)
        self.addCleanup(abierto.apagar)
        abierto.vigia.limite = 0
        self.anotar_instancia(abierto.server_address[1])
        urls = []
        with mock.patch.object(servidor, "iniciar_corrida", return_value=True) as iniciar, \
                mock.patch.object(servidor, "servir") as servir:
            escritorio.abrir(generar=True, ventana=urls.append, puerto=0)
        self.assertEqual(urls, [abierto.direccion])
        servir.assert_not_called()
        iniciar.assert_called_once_with(False, True)
        self.assertGreater(abierto.vigia.limite, 0)  # le avisó que viene una ventana

    def test_si_otro_arranque_no_responde_avisa_en_vez_de_duplicar(self):
        ocupado = escritorio.Cerrojo(self.datos / "instancia.lock")
        self.assertTrue(ocupado.tomar())
        self.addCleanup(ocupado.soltar)
        with mock.patch.object(servidor, "servir") as servir, self.assertRaises(RuntimeError):
            escritorio.abrir(ventana=lambda url: None, puerto=0, plazo=0.3)
        servir.assert_not_called()

    def test_un_error_al_arrancar_muestra_el_cuadro_y_queda_registrado(self):
        registro = logging.getLogger("inversor")
        previos = list(registro.handlers)

        def limpiar():
            for manejador in registro.handlers[:]:
                if manejador not in previos:
                    manejador.close()
                    registro.removeHandler(manejador)

        self.addCleanup(limpiar)
        with mock.patch.object(db, "abrir", side_effect=sqlite3.OperationalError("database is locked")), \
                mock.patch.object(escritorio, "avisar_error") as avisar, \
                mock.patch.object(escritorio, "PUERTO", 0), self.assertRaises(SystemExit):
            escritorio.main([])
        self.assertIn("database is locked", avisar.call_args.args[0])
        limpiar()
        self.assertIn("database is locked", (self.datos / "registro.log").read_text(encoding="utf-8"))
        self.assertFalse((self.datos / "instancia.json").exists())


class Ventana(ConCarpetaPropia):
    def test_abre_sin_barra_de_direcciones_y_con_perfil_propio(self):
        with mock.patch.object(escritorio.subprocess, "Popen") as lanzar:
            proceso = escritorio.abrir_ventana("http://127.0.0.1:8765", navegador=EDGE)
        self.assertIs(proceso, lanzar.return_value)
        argumentos = lanzar.call_args.args[0]
        self.assertEqual(argumentos[:3], [EDGE, "--app=http://127.0.0.1:8765",
                                          f"--user-data-dir={self.datos / 'ventana'}"])
        self.assertNotIn("shell", lanzar.call_args.kwargs)

    def test_sin_edge_ni_chrome_usa_el_navegador_comun(self):
        with mock.patch.object(escritorio, "buscar_navegador", return_value=None), \
                mock.patch.object(escritorio.webbrowser, "open") as abrir:
            self.assertIsNone(escritorio.abrir_ventana("http://127.0.0.1:1"))
        abrir.assert_called_once_with("http://127.0.0.1:1")


if __name__ == "__main__":
    unittest.main()
