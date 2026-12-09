"""Armado del .ico y archivos de iconos que van con el programa."""

import json
import struct
import sys
import unittest
from pathlib import Path

from inversor.nucleo import rutas

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import iconos  # noqa: E402

CARPETA = rutas.WEB / "iconos"
TAMANOS_ICO = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def png_falso(lado):
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", lado, lado) + b"\x08\x06\0\0\0" + bytes(4)


def leer_ico(datos):
    """Devuelve [(lado, png)] según el índice del archivo."""
    reservado, tipo, cantidad = struct.unpack_from("<HHH", datos)
    assert (reservado, tipo) == (0, 1)
    imagenes = []
    for i in range(cantidad):
        ancho, _, _, _, _, bits, largo, desde = struct.unpack_from("<BBBBHHII", datos, 6 + 16 * i)
        assert bits == 32
        imagenes.append((ancho or 256, datos[desde : desde + largo]))
    return imagenes


class Ico(unittest.TestCase):
    def test_arma_el_indice_y_conserva_cada_png(self):
        entradas = [png_falso(16), png_falso(256)]
        imagenes = leer_ico(iconos.armar_ico(entradas))
        self.assertEqual([lado for lado, _ in imagenes], [16, 256])
        self.assertEqual([png for _, png in imagenes], entradas)

    def test_rechaza_lo_que_no_es_png(self):
        with self.assertRaises(ValueError):
            iconos.armar_ico([b"GIF89a" + bytes(30)])


class Archivos(unittest.TestCase):
    def test_los_ico_traen_todos_los_tamanos(self):
        for nombre in ("inversor", "generar"):
            imagenes = leer_ico((CARPETA / f"{nombre}.ico").read_bytes())
            self.assertEqual(tuple(lado for lado, _ in imagenes), TAMANOS_ICO, nombre)
            for lado, png in imagenes:
                self.assertEqual(iconos.medidas(png), (lado, lado), f"{nombre} {lado}")

    def test_el_manifiesto_apunta_a_iconos_que_existen(self):
        manifiesto = json.loads((rutas.WEB / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifiesto["display"], "standalone")
        self.assertTrue(manifiesto["icons"])
        for icono in manifiesto["icons"]:
            lado = int(icono["sizes"].split("x")[0])
            self.assertEqual(iconos.medidas((rutas.WEB / icono["src"]).read_bytes()), (lado, lado))


if __name__ == "__main__":
    unittest.main()
