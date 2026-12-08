"""Migraciones y copias de seguridad de la base."""
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from inversor import db

NUEVAS = {"aportes", "perfiles", "tiempos", "tenencias", "mapa_instrumentos", "operaciones", "ordenes",
          "verificaciones"}

# La base tal como la creaba la versión 0.1.0, sin tabla de versión.
ESQUEMA_V1 = """
CREATE TABLE series (serie TEXT, fecha TEXT, valor REAL, fuente TEXT, ingestado TEXT, PRIMARY KEY (serie, fecha));
CREATE TABLE fotos (nombre TEXT, fecha TEXT, json TEXT, ingestado TEXT, PRIMARY KEY (nombre, fecha));
CREATE TABLE corridas (id INTEGER PRIMARY KEY, fecha TEXT, creado TEXT, estado TEXT, json TEXT, aprobada TEXT);
CREATE TABLE recomendaciones (corrida_id INTEGER, fecha TEXT, ticker TEXT, clase TEXT, peso REAL, precio REAL,
    moneda TEXT, ccl REAL, PRIMARY KEY (corrida_id, ticker));
CREATE TABLE llamadas_ia (corrida_id INTEGER, rol TEXT, respuesta TEXT, tokens_entrada INTEGER,
    tokens_salida INTEGER, costo_usd REAL);
INSERT INTO corridas VALUES (1, '2026-11-02', 'x', 'ok', '{"fecha": "2026-11-02"}', 'aprobada');
INSERT INTO recomendaciones VALUES (1, '2026-11-02', 'SPY', 'mercado_amplio', 1.0, 100, 'USD', 1000);
"""


def tablas(base):
    return {f[0] for f in base.execute("SELECT name FROM sqlite_master WHERE type='table'")}


class ConCarpeta(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        self.ruta = self.carpeta / "inversor.db"

    def abrir(self):
        base = db.abrir(self.ruta)
        self.addCleanup(base.close)
        return base

    def crear_v1(self):
        vieja = sqlite3.connect(self.ruta)
        vieja.executescript(ESQUEMA_V1)
        vieja.commit()
        vieja.close()


class Migraciones(ConCarpeta):
    def test_una_base_nueva_tiene_todas_las_tablas(self):
        base = self.abrir()
        self.assertTrue(NUEVAS <= tablas(base))
        self.assertEqual(db.version(base), 2)
        self.assertFalse((self.carpeta / "copias").exists())  # no hay nada que proteger

    def test_una_base_de_la_version_1_migra_sin_perder_nada(self):
        self.crear_v1()
        base = self.abrir()
        self.assertTrue(NUEVAS <= tablas(base))
        self.assertEqual(db.version(base), 2)
        self.assertEqual(db.ultima_corrida(base)["aprobada"], "aprobada")
        self.assertEqual(db.recomendaciones_por_mes(base)["2026-11"][0]["ticker"], "SPY")

    def test_antes_de_migrar_queda_una_copia_de_la_base_vieja(self):
        self.crear_v1()
        self.abrir()
        copias = list((self.carpeta / "copias").glob("antes-de-migrar-*.db"))
        self.assertEqual(len(copias), 1)
        copia = sqlite3.connect(copias[0])
        self.addCleanup(copia.close)
        self.assertNotIn("aportes", tablas(copia))
        self.assertEqual(copia.execute("SELECT COUNT(*) FROM corridas").fetchone()[0], 1)

    def test_reabrir_no_vuelve_a_migrar(self):
        self.crear_v1()
        self.abrir().close()
        base = self.abrir()
        self.assertEqual(base.execute("SELECT COUNT(*) FROM version_esquema").fetchone()[0], 2)
        self.assertEqual(len(list((self.carpeta / "copias").glob("*.db"))), 1)

    def test_si_otro_la_esta_usando_espera_en_vez_de_fallar(self):
        self.crear_v1()
        otro = sqlite3.connect(self.ruta, check_same_thread=False)
        self.addCleanup(otro.close)
        otro.execute("BEGIN IMMEDIATE")
        soltar = threading.Timer(0.4, otro.rollback)
        soltar.start()
        self.addCleanup(soltar.cancel)
        self.assertEqual(db.version(self.abrir()), 2)

    def test_varios_a_la_vez_no_chocan(self):
        self.crear_v1()
        errores = []

        def uno():
            try:
                db.abrir(self.ruta).close()
            except Exception as e:  # se informa en el hilo principal
                errores.append(e)

        hilos = [threading.Thread(target=uno) for _ in range(6)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual(errores, [])
        self.assertEqual(db.version(self.abrir()), 2)


if __name__ == "__main__":
    unittest.main()
