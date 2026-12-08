"""Pruebas de la bóveda DPAPI con contraseña y recuperación por preguntas."""

import hashlib
import hmac
import sys
import tempfile
import unittest
from pathlib import Path

from inversor.adaptadores.secretos import boveda as secretos


def cifrador_falso():
    """Cifrado autenticado determinista dependiente de `entropia` (simula DPAPI sin tocar el SO)."""

    def flujo(clave, largo):
        salida = bytearray()
        contador = 0
        while len(salida) < largo:
            salida += hashlib.sha256(clave + contador.to_bytes(4, "big")).digest()
            contador += 1
        return bytes(salida[:largo])

    def proteger(datos, entropia=None):
        clave = hashlib.sha256(b"dpapi-falso:" + (entropia or b"")).digest()
        mascara = flujo(clave, len(datos))
        cifrado = bytes(a ^ b for a, b in zip(datos, mascara))
        etiqueta = hmac.new(clave, cifrado, hashlib.sha256).digest()
        return etiqueta + cifrado

    def desproteger(blob, entropia=None):
        clave = hashlib.sha256(b"dpapi-falso:" + (entropia or b"")).digest()
        etiqueta, cifrado = blob[:32], blob[32:]
        esperada = hmac.new(clave, cifrado, hashlib.sha256).digest()
        if not hmac.compare_digest(etiqueta, esperada):
            raise secretos.ClaveIncorrecta("No se pudo descifrar.")
        mascara = flujo(clave, len(cifrado))
        return bytes(a ^ b for a, b in zip(cifrado, mascara))

    return proteger, desproteger


class BovedaSimulada(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self.tmp.name)
        self.proteger, self.desproteger = cifrador_falso()
        self.boveda = secretos.Boveda(
            "ia", carpeta=self.carpeta, proteger=self.proteger, desproteger=self.desproteger, iteraciones=1000
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_crear_bloquear_y_desbloquear_con_contrasena(self):
        self.assertEqual(
            self.boveda.estado(),
            {"existe": False, "desbloqueada": False, "disponible": True, "tiene_recuperacion": False},
        )
        self.boveda.crear(
            {"openai": "sk-secreto-openai-123"},
            "mi-pin-99",
            ["¿Nombre de tu primera mascota?", "¿Color favorito de chico?"],
            ["Fido", "Azul marino"],
        )
        self.assertTrue(self.boveda.existe())
        self.assertTrue(self.boveda.desbloqueada())
        self.assertEqual(self.boveda.obtener(), {"openai": "sk-secreto-openai-123"})

        crudo = (self.carpeta / "ia.bin").read_bytes()
        for prohibido in (b"sk-secreto-openai-123", b"mi-pin-99", b"primera mascota", b"Fido", b"Azul marino"):
            self.assertNotIn(prohibido, crudo)

        self.boveda.bloquear()
        self.assertFalse(self.boveda.desbloqueada())
        self.assertEqual(self.boveda.obtener(), {})
        with self.assertRaises(secretos.ClaveIncorrecta):
            self.boveda.desbloquear("otro-pin")
        self.assertEqual(self.boveda.desbloquear("mi-pin-99"), {"openai": "sk-secreto-openai-123"})
        self.assertTrue(self.boveda.desbloqueada())

    def test_recuperacion_con_dos_preguntas_y_normalizacion(self):
        self.boveda.crear(
            {"openai": "sk-secreto-openai-123"},
            "mi-pin-99",
            ["¿Primera mascota?", "¿Ciudad donde naciste?"],
            ["Fido", "Mar del Plata"],
        )
        self.boveda.bloquear()
        self.assertEqual(self.boveda.preguntas(), ["¿Primera mascota?", "¿Ciudad donde naciste?"])

        with self.assertRaises(secretos.ClaveIncorrecta):
            self.boveda.recuperar(["Otro", "Mar del Plata"], "nuevo-pin-42")
        with self.assertRaises(secretos.ClaveIncorrecta):
            self.boveda.recuperar(["Fido", "Rosario"], "nuevo-pin-42")

        datos = self.boveda.recuperar(["  FIDO ", "  mar   del   PLATA "], "nuevo-pin-42")
        self.assertEqual(datos, {"openai": "sk-secreto-openai-123"})
        self.assertTrue(self.boveda.desbloqueada())

        self.boveda.bloquear()
        with self.assertRaises(secretos.ClaveIncorrecta):
            self.boveda.desbloquear("mi-pin-99")
        self.assertEqual(self.boveda.desbloquear("nuevo-pin-42"), {"openai": "sk-secreto-openai-123"})

    def test_actualizar_conserva_sobres_y_preguntas(self):
        self.boveda.crear({"openai": "sk-1"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
        self.boveda.actualizar({"openai": "sk-1", "gemini": "AIza-2"})
        self.boveda.bloquear()
        with self.assertRaises(secretos.BovedaBloqueada):
            self.boveda.actualizar({"openai": "sk-3"})
        self.assertEqual(self.boveda.desbloquear("pin-1234"), {"openai": "sk-1", "gemini": "AIza-2"})
        self.boveda.bloquear()
        self.assertEqual(self.boveda.recuperar(["r1", "r2"], "pin-5678"), {"openai": "sk-1", "gemini": "AIza-2"})

    def test_validaciones_de_alta_y_archivo_corrupto(self):
        for contrasena in ("", "123", "   "):
            with self.assertRaises(ValueError):
                self.boveda.crear({"openai": "sk-1"}, contrasena, ["P1?", "P2?"], ["R1", "R2"])
        for preguntas, respuestas in (
            (["P1?"], ["R1", "R2"]),
            (["", "P2?"], ["R1", "R2"]),
            (["P1?", "P2?"], ["R1", "  "]),
        ):
            with self.assertRaises(ValueError):
                self.boveda.crear({"openai": "sk-1"}, "pin-1234", preguntas, respuestas)
        self.assertFalse(self.boveda.existe())
        self.assertEqual(list(self.carpeta.glob("*.tmp")), [])

        def falla(_datos, _entropia=None):
            raise OSError("disco lleno")

        fallida = secretos.Boveda(
            "ia", carpeta=self.carpeta, proteger=falla, desproteger=self.desproteger, iteraciones=1000
        )
        with self.assertRaises(secretos.ErrorSecretos):
            fallida.crear({"openai": "sk-1"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
        self.assertEqual(list(self.carpeta.glob("*.tmp")), [])

        (self.carpeta / "ia.bin").write_bytes(b"{roto")
        with self.assertRaises(secretos.ErrorSecretos):
            self.boveda.desbloquear("pin-1234")
        with self.assertRaises(secretos.ErrorSecretos):
            self.boveda.preguntas()
        self.boveda.borrar()
        self.assertFalse(self.boveda.existe())

    def test_recuperar_actualiza_iteraciones_si_cambiaron(self):
        self.boveda.crear({"openai": "sk-1"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
        nueva = secretos.Boveda(
            "ia", carpeta=self.carpeta, proteger=self.proteger, desproteger=self.desproteger, iteraciones=2000
        )
        self.assertEqual(nueva.recuperar(["r1", "r2"], "pin-5678"), {"openai": "sk-1"})
        nueva.bloquear()
        self.assertEqual(nueva.desbloquear("pin-5678"), {"openai": "sk-1"})
        nueva.bloquear()
        self.assertEqual(nueva.recuperar(["r1", "r2"], "pin-9999"), {"openai": "sk-1"})

    def test_iteraciones_corruptas_lanzan_error_secretos(self):
        import json

        self.boveda.crear({"openai": "sk-1"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
        ruta = self.carpeta / "ia.bin"
        base = json.loads(ruta.read_text(encoding="utf-8"))
        for malo in ("abc", -1, 0, True, []):
            ruta.write_text(json.dumps({**base, "iteraciones": malo}), encoding="utf-8")
            self.boveda.bloquear()
            with self.assertRaises(secretos.ErrorSecretos):
                self.boveda.desbloquear("pin-1234")
            with self.assertRaises(secretos.ErrorSecretos):
                self.boveda.recuperar(["r1", "r2"], "pin-5678")

    def test_replace_fallido_no_deja_tmp_y_crear_no_sobrescribe(self):
        from unittest import mock

        with mock.patch.object(Path, "replace", side_effect=OSError("permiso denegado")):
            with self.assertRaises(secretos.ErrorSecretos):
                self.boveda.crear({"openai": "sk-1"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
        self.assertEqual(list(self.carpeta.glob("*.tmp")), [])
        self.assertFalse(self.boveda.existe())

        self.boveda.crear({"openai": "sk-1"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
        with self.assertRaises(secretos.ErrorSecretos):
            self.boveda.crear({"gemini": "AIza-2"}, "otro-pin", ["A?", "B?"], ["C", "D"])
        self.boveda.guardar_clave("gemini", "AIza-2")
        self.assertEqual(self.boveda.obtener(), {"openai": "sk-1", "gemini": "AIza-2"})
        self.boveda.quitar_clave("openai")
        self.assertEqual(self.boveda.obtener(), {"gemini": "AIza-2"})


@unittest.skipUnless(sys.platform == "win32", "DPAPI solo existe en Windows")
class DpapiWindows(unittest.TestCase):
    def test_dpapi_real_en_windows(self):
        self.assertTrue(secretos.disponible())
        blob = secretos.proteger_dpapi(b"secreto-real", b"entropia-1")
        self.assertNotIn(b"secreto-real", blob)
        self.assertEqual(secretos.desproteger_dpapi(blob, b"entropia-1"), b"secreto-real")
        with self.assertRaises(secretos.ClaveIncorrecta):
            secretos.desproteger_dpapi(blob, b"entropia-2")

        with tempfile.TemporaryDirectory() as tmp:
            b = secretos.Boveda("ia", carpeta=Path(tmp), iteraciones=1000)
            b.crear({"gemini": "AIza-prueba"}, "clave-segura", ["P1?", "P2?"], ["Uno", "Dos"])
            b.bloquear()
            self.assertEqual(b.desbloquear("clave-segura"), {"gemini": "AIza-prueba"})
            b.bloquear()
            self.assertEqual(b.recuperar(["uno", "dos"], "clave-nueva"), {"gemini": "AIza-prueba"})


if __name__ == "__main__":
    unittest.main()
