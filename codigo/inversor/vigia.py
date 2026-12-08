"""Decide cuándo apagar el programa de escritorio según las ventanas abiertas.

Cada ventana manda un latido cada 10 s y avisa al cerrarse. El aviso es lo que apaga rápido; el silencio
es solo un respaldo, porque el navegador frena los temporizadores de las ventanas ocultas o minimizadas.
"""
import threading
import time

GRACIA_INICIAL = 120        # esperando que aparezca una ventana
GRACIA_ADIOS = 5            # por si fue una recarga de la página
SILENCIO = 300              # sin latidos y sin proceso del navegador
SILENCIO_CON_VENTANA = 1800  # sin latidos pero con el navegador vivo
SALTO = 30                  # si entre dos revisiones pasó más, la PC estuvo suspendida


class Vigia:
    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self.cerrojo = threading.Lock()
        self.ventanas = {}  # id de ventana -> último latido
        self.revisado = reloj()
        self.limite = self.revisado + GRACIA_INICIAL  # sin ventanas, no apagar antes de esto

    def latido(self, ventana):
        with self.cerrojo:
            self.ventanas[ventana] = self.reloj()

    def adios(self, ventana):
        with self.cerrojo:
            if self.ventanas.pop(ventana, None) is not None and not self.ventanas:
                self.limite = self.reloj() + GRACIA_ADIOS

    def esperar_ventana(self):
        """Se está por abrir una ventana: darle tiempo a cargar."""
        with self.cerrojo:
            self.limite = max(self.limite, self.reloj() + GRACIA_INICIAL)

    def hay_que_apagar(self, ocupado=False, navegador_vivo=False):
        with self.cerrojo:
            ahora = self.reloj()
            if ahora - self.revisado > SALTO:
                self.ventanas = dict.fromkeys(self.ventanas, ahora)
                self.limite = max(self.limite, ahora + GRACIA_INICIAL)
            self.revisado = ahora
            silencio = SILENCIO_CON_VENTANA if navegador_vivo else SILENCIO
            self.ventanas = {v: t for v, t in self.ventanas.items() if ahora - t < silencio}
            return not ocupado and not self.ventanas and ahora >= self.limite
