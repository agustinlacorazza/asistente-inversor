"""Cuándo se apaga el programa de escritorio, con un reloj falso."""

import unittest

from inversor.api.vigia import Vigia


class Reloj:
    def __init__(self):
        self.ahora = 1000.0

    def __call__(self):
        return self.ahora


class Apagado(unittest.TestCase):
    def setUp(self):
        self.reloj = Reloj()
        self.vigia = Vigia(self.reloj)

    def pasar(self, segundos, ocupado=False, navegador_vivo=False):
        """Avanza de a un segundo, como el programa real. Devuelve si en algún momento tocó apagar."""
        for _ in range(segundos):
            self.reloj.ahora += 1
            if self.vigia.hay_que_apagar(ocupado=ocupado, navegador_vivo=navegador_vivo):
                return True
        return False

    def test_espera_a_que_aparezca_la_primera_ventana(self):
        self.assertFalse(self.pasar(110))
        self.assertTrue(self.pasar(15))

    def test_con_latidos_sigue_abierto(self):
        for _ in range(100):
            self.vigia.latido("a")
            self.assertFalse(self.pasar(10))

    def test_al_cerrar_la_ventana_se_apaga_en_pocos_segundos(self):
        self.vigia.latido("a")
        self.vigia.adios("a")
        self.assertFalse(self.pasar(4))
        self.assertTrue(self.pasar(2))

    def test_recargar_la_pagina_no_apaga(self):
        self.vigia.latido("a")
        self.vigia.adios("a")
        self.pasar(2)
        self.vigia.latido("b")
        self.assertFalse(self.pasar(60))

    def test_cerrar_una_de_dos_ventanas_no_apaga(self):
        self.vigia.latido("a")
        self.vigia.latido("b")
        self.vigia.adios("a")
        self.assertFalse(self.pasar(60))

    def test_mientras_genera_no_se_apaga_y_despues_si(self):
        self.vigia.latido("a")
        self.vigia.adios("a")
        self.assertFalse(self.pasar(600, ocupado=True))
        self.assertTrue(self.pasar(1))

    def test_un_adios_perdido_se_resuelve_por_silencio(self):
        self.vigia.latido("a")
        self.assertFalse(self.pasar(290))  # una ventana minimizada late cada un minuto o más
        self.assertTrue(self.pasar(20))

    def test_con_el_navegador_vivo_espera_mucho_mas(self):
        self.vigia.latido("a")
        self.assertFalse(self.pasar(1700, navegador_vivo=True))
        self.assertTrue(self.pasar(120, navegador_vivo=True))

    def test_despues_de_suspender_la_pc_vuelve_a_contar(self):
        self.vigia.latido("a")
        self.reloj.ahora += 8 * 3600  # la PC durmió: no hubo revisiones en el medio
        self.assertFalse(self.vigia.hay_que_apagar())
        self.assertFalse(self.pasar(60))

    def test_un_segundo_arranque_da_tiempo_a_su_ventana(self):
        self.vigia.latido("a")
        self.vigia.adios("a")
        self.vigia.esperar_ventana()
        self.assertFalse(self.pasar(100))


if __name__ == "__main__":
    unittest.main()
