"""Pruebas reales de procesos, modo seguro, geometría de ventana y apertura de carpetas (`10` §8-§15)."""

from __future__ import annotations

import faulthandler
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient
from inversor.api import dependencias as deps
from inversor.api.app import crear_app
from inversor.escritorio import instancia, modo, modo_seguro, ventana
from inversor.nucleo import rutas


def _entorno_aislado(carpeta_datos: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["INVERSOR_DATOS"] = str(carpeta_datos)
    raiz = Path(__file__).resolve().parents[4]
    env["PYTHONPATH"] = str(raiz / "codigo")
    return env


def _leer_instancia_hasta_lista(carpeta_local: Path, timeout_s: float = 10.0) -> dict:
    archivo = carpeta_local / "instancia.json"
    limite = time.monotonic() + timeout_s
    while time.monotonic() < limite:
        if archivo.is_file():
            try:
                datos = json.loads(archivo.read_text(encoding="utf-8"))
                puerto = int(datos["puerto"])
                if instancia.salud(puerto) is not None:
                    return datos
            except (OSError, ValueError, KeyError, TypeError):
                pass
        time.sleep(0.05)
    raise AssertionError("El proceso real no dejó instancia.json con /api/v1/salud en tiempo.")


class ProcesosReales(unittest.TestCase):
    def test_proceso_real_instancia_unica_arranque_rapido_y_cierre_limpio(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            datos = Path(tmp) / "datos"
            datos.mkdir()
            local = datos / "local"
            registro = datos / "registro"
            env = _entorno_aislado(datos)

            proc1 = subprocess.Popen(
                [sys.executable, "-m", "inversor.escritorio.principal", "--sin-ventana", "--puerto", "0"],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            try:
                info = _leer_instancia_hasta_lista(local)
                puerto = int(info["puerto"])
                token_ctrl = info["token_control"]
                pid_inicial = int(info["pid"])
                self.assertTrue(instancia.proceso_vivo(pid_inicial))

                # Segundo proceso contra la misma carpeta de datos no levanta otro servidor
                proc2 = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "inversor.escritorio.principal",
                        "--sin-ventana",
                        "--puerto",
                        str(puerto),
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertEqual(proc2.returncode, 0, proc2.stderr)
                self.assertIsNotNone(instancia.salud(puerto))
                self.assertEqual(
                    int(json.loads((local / "instancia.json").read_text(encoding="utf-8"))["pid"]),
                    pid_inicial,
                )

                # Medición de arranque_ms en registro/inversor.log (umbral <= 2500 ms)
                log_texto = (registro / "inversor.log").read_text(encoding="utf-8")
                coincidencia = re.search(r"arranque_ms=(\d+)", log_texto)
                self.assertIsNotNone(coincidencia, log_texto)
                arranque_ms = int(coincidencia.group(1))
                self.assertLessEqual(arranque_ms, 2500)

                # Cierre limpio vía /api/v1/app/cierre
                codigo, resp = instancia.pedir(
                    puerto,
                    "POST",
                    "/api/v1/app/cierre",
                    {},
                    token_control=token_ctrl,
                    espera=5,
                )
                self.assertEqual((codigo, resp), (200, {"cerrando": True}))
                self.assertEqual(proc1.wait(timeout=10), 0)
                self.assertFalse((local / "instancia.json").exists())
            finally:
                if proc1.poll() is None:
                    proc1.terminate()
                    proc1.wait(timeout=5)


class ModoSeguroYVentana(unittest.TestCase):
    def test_modo_seguro_tras_tres_fallos_y_reinicio_al_mostrar(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            local = Path(tmp) / "local"
            reg = Path(tmp) / "registro"

            def cerrar_faulthandler() -> None:
                faulthandler.disable()
                if modo_seguro._FAULTHANDLER_FH is not None:
                    modo_seguro._FAULTHANDLER_FH.close()
                    modo_seguro._FAULTHANDLER_FH = None

            self.addCleanup(cerrar_faulthandler)
            ruta_fallos = modo_seguro.habilitar_faulthandler(reg)
            self.assertTrue(ruta_fallos.is_file())
            cerrar_faulthandler()

            self.assertFalse(modo_seguro.registrar_intento_arranque(local))  # 1
            self.assertFalse(modo_seguro.registrar_intento_arranque(local))  # 2
            self.assertFalse(modo_seguro.registrar_intento_arranque(local))  # 3
            self.assertTrue(modo_seguro.registrar_intento_arranque(local))  # 4 -> modo seguro

            modo_seguro.marcar_ventana_mostrada(local)
            self.assertFalse(modo_seguro.registrar_intento_arranque(local))

    def test_geometria_ventana_y_clamp_fuera_de_pantalla(self):
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp) / "local"
            geo0 = ventana.cargar_geometria(local, pantalla=(1920, 1080))
            self.assertEqual((geo0["width"], geo0["height"], geo0["dark"]), (1280, 820, True))

            # Coordenadas completamente fuera de pantalla vuelven al centro visible
            ventana.guardar_geometria(local, width=1100, height=720, x=5000, y=5000, dark=False)
            geo1 = ventana.cargar_geometria(local, pantalla=(1920, 1080))
            self.assertEqual(geo1["dark"], False)
            self.assertLess(geo1["x"], 1920)
            self.assertLess(geo1["y"], 1080)

    def test_html_carga_modo_seguro_y_confirmacion_cierre(self):
        html = ventana.html_pantalla_carga(oscuro=False, modo_seguro=True)
        self.assertIn("modo seguro", html.lower())
        with mock.patch("ctypes.WinDLL") as windll:
            windll.return_value.MessageBoxW.return_value = 2  # IDCANCEL
            self.assertFalse(ventana.confirmar_cierre_con_trabajo())
            windll.return_value.MessageBoxW.return_value = 1  # IDOK
            self.assertTrue(ventana.confirmar_cierre_con_trabajo())


class ModosYRutas(unittest.TestCase):
    def test_detectar_modo_soporta_prueba_y_desarrollo(self):
        self.assertEqual(modo.detectar(congelado=False, env={}), "desarrollo")
        self.assertEqual(modo.detectar(congelado=True, env={"INVERSOR_PACK_ID": "InversorPrueba"}), "prueba")
        self.assertEqual(modo.detectar(congelado=True, env={}), "instalado")
        self.assertEqual(
            modo.detectar(
                congelado=True, ejecutable=Path(r"C:\AppData\Local\InversorPrueba\current\Inversor.exe"), env={}
            ),
            "prueba",
        )

    def test_abrir_descargas_y_datos_crean_carpetas_y_llaman_sistema(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            app = crear_app(puerto=8765, modo="desarrollo")
            secreto = app.state.inversor.sesion.secreto_inicial
            cliente = TestClient(app, base_url="http://127.0.0.1:8765")
            cab_base = {
                "Host": "127.0.0.1:8765",
                "Origin": "http://127.0.0.1:8765",
                "Sec-Fetch-Site": "same-origin",
                "X-Inversor": "1",
            }
            canje = cliente.post("/api/v1/sesion", json={"k": secreto}, headers=cab_base)
            self.assertEqual(canje.status_code, 204)

            descargas = base / "descargas"
            datos = base / "datos"
            with (
                mock.patch.object(rutas, "DATOS", datos),
                mock.patch.object(deps, "carpeta_descargas", return_value=descargas),
                mock.patch.object(os, "startfile", create=True) as startfile,
            ):
                r1 = cliente.post("/api/v1/app/abrir-descargas", headers=cab_base)
                r2 = cliente.post("/api/v1/app/abrir-datos", headers=cab_base)
            self.assertEqual(r1.status_code, 204)
            self.assertEqual(r2.status_code, 204)
            self.assertTrue(descargas.is_dir())
            self.assertTrue(datos.is_dir())
            startfile.assert_has_calls([mock.call(str(descargas)), mock.call(str(datos))])
