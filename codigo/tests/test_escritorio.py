"""Aplicación de escritorio: sin abrir ventanas ni depender de lo instalado."""
import unittest
from pathlib import Path

from inversor import escritorio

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


if __name__ == "__main__":
    unittest.main()
