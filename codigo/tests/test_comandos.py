"""La línea de comandos arranca y cierra."""
import contextlib
import io
import unittest
from unittest import mock


class Comandos(unittest.TestCase):
    def test_app_abre_el_panel_y_se_cierra_con_ctrl_c(self):
        from inversor import servidor
        from inversor.__main__ import main
        activos = []

        def interrumpir(self):
            activos.append(self)
            raise KeyboardInterrupt

        salida = io.StringIO()
        with mock.patch.object(servidor.Servidor, "esperar", interrumpir), contextlib.redirect_stdout(salida):
            main(["app", "--puerto", "0", "--sin-navegador"])
        self.assertIn(activos[0].direccion, salida.getvalue())
        self.assertIn("Cerrado.", salida.getvalue())
        self.assertFalse(activos[0].hilo.is_alive())


if __name__ == "__main__":
    unittest.main()
