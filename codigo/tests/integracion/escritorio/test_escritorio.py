"""Aplicación de escritorio: instancia única, registro, errores y accesos (`10` §8-§15)."""

import json
import logging
import os
import socket
import sqlite3
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import conexion
from inversor.api import servidor
from inversor.escritorio import instancia
from inversor.escritorio import principal as escritorio
from inversor.nucleo import rutas


class ConCarpetaPropia(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(carpeta.cleanup)
        self.datos = Path(carpeta.name) / "datos"
        self.datos.mkdir()
        self.local = self.datos / "local"
        self.local.mkdir(parents=True, exist_ok=True)
        self.registro = self.datos / "registro"
        self.registro.mkdir(parents=True, exist_ok=True)
        parche = mock.patch.object(rutas, "DATOS", self.datos)
        parche.start()
        self.addCleanup(parche.stop)

    def anotar_instancia(self, puerto, token_control=None, huella=None, pid=None):
        datos = {
            "puerto": puerto,
            "pid": os.getpid() if pid is None else pid,
        }
        if token_control is not None:
            datos["token_control"] = token_control
        if huella is not None:
            datos["huella"] = huella
        (self.local / "instancia.json").write_text(json.dumps(datos), encoding="utf-8")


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


class Instancia(ConCarpetaPropia):
    def test_reconoce_un_inversor_abierto(self):
        puerto = servidor_falso(self, b'{"app": "inversor"}')
        self.anotar_instancia(puerto)
        activo = instancia.instancia_activa(self.local, 0)
        self.assertIsNotNone(activo)
        self.assertEqual(activo[0], puerto)

    def test_ignora_otro_programa_en_ese_puerto(self):
        self.anotar_instancia(servidor_falso(self, b'{"app": "otra cosa"}'))
        self.assertIsNone(instancia.instancia_activa(self.local, 0))
        self.anotar_instancia(servidor_falso(self, b"<html>hola</html>"))
        self.assertIsNone(instancia.instancia_activa(self.local, 0))

    def test_sin_archivo_o_roto_no_hay_instancia(self):
        self.assertIsNone(instancia.instancia_activa(self.local, 0))
        (self.local / "instancia.json").write_text("{", encoding="utf-8")
        self.assertIsNone(instancia.instancia_activa(self.local, 0))

    def test_encuentra_el_panel_abierto_sin_instancia_json(self):
        puerto = servidor_falso(self, b'{"app": "inversor"}')
        activo = instancia.instancia_activa(self.local, puerto)
        self.assertIsNotNone(activo)
        self.assertEqual(activo[0], puerto)

    def test_el_mutex_es_de_uno_solo(self):
        huella = rutas.huella_ruta(self.datos)
        uno = instancia.MutexInstancia(huella, self.local)
        otro = instancia.MutexInstancia(huella, self.local)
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
            visto["instancia"] = json.loads((self.local / "instancia.json").read_text(encoding="utf-8"))

        with mock.patch.object(servidor, "iniciar_corrida") as iniciar:
            escritorio.abrir(ejecutar_ui=ventana, puerto=0, modo_app="desarrollo")
        puerto = visto["instancia"]["puerto"]
        self.assertTrue(visto["url"].startswith(f"http://127.0.0.1:{puerto}/#k="))
        self.assertTrue(visto["instancia"].get("token_control"))
        iniciar.assert_not_called()
        self.assertFalse((self.local / "instancia.json").exists())
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", puerto), timeout=2)
        self.assertTrue((self.datos / "inversor.db").is_file())  # la base se abre antes de mostrar la ventana

    def test_con_generar_arranca_la_corrida(self):
        with mock.patch.object(servidor, "iniciar_corrida") as iniciar:
            escritorio.abrir(generar=True, ejecutar_ui=lambda url: None, puerto=0, modo_app="desarrollo")
        iniciar.assert_called_once_with(False, True)

    def test_el_segundo_arranque_no_levanta_otro_servidor(self):
        abierto = servidor.servir(puerto=0, abrir_navegador=False)
        self.addCleanup(abierto.apagar)
        abierto.huella = escritorio.huella_actual("desarrollo")
        self.anotar_instancia(abierto.server_address[1], token_control=abierto.token_control)
        traer_cb = mock.MagicMock()
        abierto.definir_traer_al_frente(traer_cb)
        urls = []
        with (
            mock.patch.object(abierto.gestor, "lanzar") as lanzar,
            mock.patch.object(servidor, "servir") as servir,
        ):
            escritorio.abrir(generar=True, ejecutar_ui=urls.append, puerto=0, modo_app="desarrollo")
        self.assertTrue(urls[0].startswith(f"{abierto.direccion}/#k="))
        servir.assert_not_called()
        lanzar.assert_called_once_with("informe_mensual", {"descargar": True, "ia": None})
        traer_cb.assert_called_once()

    def test_si_otro_arranque_no_responde_avisa_en_vez_de_duplicar(self):
        ocupado = instancia.MutexInstancia(rutas.huella_ruta(self.datos), self.local)
        self.assertTrue(ocupado.tomar())
        self.addCleanup(ocupado.soltar)
        with mock.patch.object(servidor, "servir") as servir, self.assertRaises(RuntimeError):
            escritorio.abrir(ejecutar_ui=lambda url: None, puerto=0, plazo=0.3, modo_app="desarrollo")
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
        with (
            mock.patch.object(conexion, "abrir", side_effect=sqlite3.OperationalError("database is locked")),
            mock.patch.object(escritorio, "avisar_error") as avisar,
            mock.patch.object(escritorio, "PUERTO", 0),
            self.assertRaises(SystemExit),
        ):
            escritorio.main([])
        self.assertIn("database is locked", avisar.call_args.args[0])
        limpiar()
        self.assertIn("database is locked", (self.registro / "inversor.log").read_text(encoding="utf-8"))
        self.assertFalse((self.local / "instancia.json").exists())


class Avisos(ConCarpetaPropia):
    def avisado(self, argumentos, **parche):
        """Corre `main` con una falla y devuelve el texto del cuadro."""
        ((nombre, falla),) = parche.items()
        with (
            mock.patch.object(escritorio, "preparar_registro"),
            mock.patch.object(escritorio, nombre, side_effect=falla),
            mock.patch.object(escritorio, "avisar_error") as avisar,
            self.assertRaises(SystemExit) as salida,
        ):
            escritorio.main(argumentos)
        self.assertEqual(salida.exception.code, 1)
        return avisar.call_args.args[0]

    def test_sin_puerto_libre_tambien_se_ve_el_cuadro(self):
        texto = self.avisado([], abrir=SystemExit("No hay un puerto libre."))
        self.assertIn("No hay un puerto libre.", texto)

    def test_el_fallo_al_instalar_dice_que_fallo(self):
        texto = self.avisado(["--instalar"], accesos=RuntimeError("acceso denegado"))
        self.assertIn("accesos directos", texto)
        self.assertIn("acceso denegado", texto)


class Accesos(ConCarpetaPropia):
    def test_usa_el_python_del_proyecto_si_existe(self):
        raiz = self.datos
        self.assertEqual(
            escritorio.python_sin_consola(raiz, which=lambda _: r"C:\Windows\pyw.exe"), r"C:\Windows\pyw.exe"
        )
        self.assertEqual(
            escritorio.python_sin_consola(raiz, which=lambda _: None, ejecutable=r"C:\Py\python.exe"),
            str(Path(r"C:\Py\pythonw.exe")),
        )
        propio = raiz / ".venv" / "Scripts" / "pythonw.exe"
        propio.parent.mkdir(parents=True)
        propio.write_bytes(b"")
        self.assertEqual(escritorio.python_sin_consola(raiz, which=lambda _: None), str(propio))

    def test_pasa_las_rutas_como_argumentos(self):
        with mock.patch.object(escritorio.subprocess, "run") as correr:
            correr.return_value.returncode = 0
            escritorio.accesos()
        ordenes = [llamada.args[0] for llamada in correr.call_args_list]
        self.assertEqual(len(ordenes), 4)
        for orden in ordenes:
            self.assertNotIn("-Command", orden)
            self.assertEqual(orden[orden.index("-File") + 1], str(escritorio.GUION))
            self.assertTrue(Path(orden[orden.index("-Programa") + 1]).is_file())
            self.assertTrue(Path(orden[orden.index("-Icono") + 1]).is_file())
        self.assertEqual({o[o.index("-Lugar") + 1] for o in ordenes}, {"Escritorio", "Inicio"})
        self.assertEqual(sum("-Generar" in o for o in ordenes), 2)

    def test_un_fallo_de_powershell_no_pasa_inadvertido(self):
        with mock.patch.object(escritorio.subprocess, "run") as correr, self.assertRaises(RuntimeError):
            correr.return_value.returncode = 1
            correr.return_value.stderr = b"acceso denegado"
            escritorio.accesos()

    @unittest.skipUnless(os.name == "nt", "accesos directos de Windows")
    def test_crea_y_quita_accesos_de_verdad(self):
        carpeta = self.datos / "Menu de prueba"
        escritorio.accesos(carpeta=carpeta)
        nombres = sorted(p.name for p in carpeta.iterdir())
        self.assertEqual(nombres, ["Inversor · Generar informe.lnk", "Inversor.lnk"])
        leer = (
            "param($ruta)",
            "[Console]::OutputEncoding = [Text.Encoding]::UTF8",
            "$a = (New-Object -ComObject WScript.Shell).CreateShortcut($ruta)",
            "$a.TargetPath; $a.Arguments; $a.IconLocation",
        )
        guion = self.datos / "leer.ps1"
        guion.write_text("; ".join(leer).replace("; ", chr(10), 1), encoding="ascii")
        salida = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(guion),
                str(carpeta / "Inversor · Generar informe.lnk"),
            ],
            capture_output=True,
            check=True,
            timeout=60,
        ).stdout.decode("utf-8-sig")
        objetivo, argumentos, icono = salida.splitlines()[:3]
        self.assertTrue(objetivo.strip().lower().endswith("w.exe"), objetivo)
        self.assertTrue(argumentos.strip().endswith('Inversor.pyw" --generar'), argumentos)
        self.assertTrue(icono.strip().endswith("generar.ico,0"), icono)
        escritorio.accesos(quitar=True, carpeta=carpeta)
        self.assertEqual(list(carpeta.iterdir()), [])
