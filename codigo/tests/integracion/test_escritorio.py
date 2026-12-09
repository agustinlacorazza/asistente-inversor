"""Aplicación de escritorio: sin abrir ventanas ni depender de lo instalado."""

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
from inversor.escritorio import principal as escritorio
from inversor.nucleo import rutas

ENTORNO = {
    "ProgramFiles": r"C:\Program Files",
    "ProgramFiles(x86)": r"C:\Program Files (x86)",
    "LOCALAPPDATA": r"C:\Users\x\AppData\Local",
}
EDGE = str(Path(r"C:\Program Files (x86)", "Microsoft", "Edge", "Application", "msedge.exe"))
CHROME = str(Path(r"C:\Program Files", "Google", "Chrome", "Application", "chrome.exe"))
CHROME_USUARIO = str(Path(r"C:\Users\x\AppData\Local", "Google", "Chrome", "Application", "chrome.exe"))


class Navegador(unittest.TestCase):
    def buscar(self, instalados, registro=None):
        return escritorio.buscar_navegador(
            ENTORNO, existe=lambda ruta: ruta in instalados, registro=lambda nombre: (registro or {}).get(nombre)
        )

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
        parche = mock.patch.object(rutas, "DATOS", self.datos)
        parche.start()
        self.addCleanup(parche.stop)

    def anotar_instancia(self, puerto, token_control=None):
        datos = {"puerto": puerto, "pid": 1}
        if token_control is not None:
            datos["token_control"] = token_control
        (self.datos / "instancia.json").write_text(json.dumps(datos), encoding="utf-8")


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
        self.assertTrue(visto["url"].startswith(f"http://127.0.0.1:{puerto}/#k="))
        self.assertTrue(visto["instancia"].get("token_control"))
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
        self.anotar_instancia(abierto.server_address[1], token_control=abierto.token_control)
        urls = []
        with (
            mock.patch.object(abierto.gestor, "lanzar") as lanzar,
            mock.patch.object(servidor, "servir") as servir,
        ):
            escritorio.abrir(generar=True, ventana=urls.append, puerto=0)
        self.assertTrue(urls[0].startswith(f"{abierto.direccion}/#k="))
        servir.assert_not_called()
        lanzar.assert_called_once_with("informe_mensual", {"descargar": True, "ia": None})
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
        with (
            mock.patch.object(conexion, "abrir", side_effect=sqlite3.OperationalError("database is locked")),
            mock.patch.object(escritorio, "avisar_error") as avisar,
            mock.patch.object(escritorio, "PUERTO", 0),
            self.assertRaises(SystemExit),
        ):
            escritorio.main([])
        self.assertIn("database is locked", avisar.call_args.args[0])
        limpiar()
        self.assertIn("database is locked", (self.datos / "registro.log").read_text(encoding="utf-8"))
        self.assertFalse((self.datos / "instancia.json").exists())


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
        self.assertEqual(len(ordenes), 4)  # dos accesos en el escritorio y dos en el menú Inicio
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


class Ventana(ConCarpetaPropia):
    def test_abre_sin_barra_de_direcciones_y_con_perfil_propio(self):
        with mock.patch.object(escritorio.subprocess, "Popen") as lanzar:
            proceso = escritorio.abrir_ventana("http://127.0.0.1:8765", navegador=EDGE)
        self.assertIs(proceso, lanzar.return_value)
        argumentos = lanzar.call_args.args[0]
        self.assertEqual(
            argumentos[:3], [EDGE, "--app=http://127.0.0.1:8765", f"--user-data-dir={self.datos / 'ventana'}"]
        )
        self.assertNotIn("shell", lanzar.call_args.kwargs)

    def test_la_ventana_no_inicia_sesion_ni_sincroniza_la_cuenta(self):
        # Sin esto, Edge entra solo con la cuenta de Windows y copia historial y contraseñas al perfil.
        with mock.patch.object(escritorio.subprocess, "Popen") as lanzar:
            escritorio.abrir_ventana("http://127.0.0.1:1", navegador=EDGE)
        argumentos = lanzar.call_args.args[0]
        self.assertIn("--disable-features=msImplicitSignin", argumentos)
        self.assertIn("--disable-sync", argumentos)

    def test_sin_edge_ni_chrome_usa_el_navegador_comun(self):
        with (
            mock.patch.object(escritorio, "buscar_navegador", return_value=None),
            mock.patch.object(escritorio.webbrowser, "open") as abrir,
        ):
            self.assertIsNone(escritorio.abrir_ventana("http://127.0.0.1:1"))
        abrir.assert_called_once_with("http://127.0.0.1:1")


if __name__ == "__main__":
    unittest.main()
