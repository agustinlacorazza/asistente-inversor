import copy
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite, conexion, repositorios
from inversor.adaptadores.fuentes import data912, http, ingesta
from inversor.config.carga import config, planes_config
from inversor.config.validacion import validar_planes
from inversor.nucleo import rutas
from inversor.nucleo.fechas import hoy as hoy_actual


class Configuracion(unittest.TestCase):
    def test_la_del_proyecto_es_valida_y_no_inventa_prima_ni_costos(self):
        datos = config("planes")
        self.assertEqual(validar_planes(datos), [])
        if datos["prima_acciones"]["valor_anual_pct"] is not None:
            self.assertTrue(datos["prima_acciones"]["fuente"] and datos["prima_acciones"]["fecha"])

    def test_errores_en_espaniol(self):
        datos = copy.deepcopy(config("planes"))
        datos["prima_acciones"] = {"valor_anual_pct": 4, "fuente": None, "fecha": None}
        datos["perfiles"]["alto"]["limites"]["cripto"] = 500
        errores = " ".join(validar_planes(datos))
        self.assertIn("fuente", errores)
        self.assertIn("cripto", errores)
        self.assertTrue(validar_planes({}))

    def test_lo_del_usuario_va_encima_y_la_referencia_se_reemplaza(self):
        with tempfile.TemporaryDirectory() as carpeta:
            (Path(carpeta) / "planes_usuario.json").write_text(
                '{"perfiles": {"moderado": {"referencia": {"SPY": 100}}}, "robustez_pp": 0.5}', encoding="utf-8"
            )
            with mock.patch.object(rutas, "DATOS", Path(carpeta)):
                datos = planes_config()
        self.assertEqual(datos["perfiles"]["moderado"]["referencia"], {"SPY": 100})
        self.assertEqual(datos["robustez_pp"], 0.5)
        self.assertIn("limites", datos["perfiles"]["moderado"])


class HistoriaDeBonos(unittest.TestCase):
    def puntos(self, valores):
        return [(date(2024, 1, 1) + timedelta(days=i), v) for i, v in enumerate(valores)]

    def test_saca_los_picos_aislados_y_conserva_los_saltos_que_quedan(self):
        self.assertEqual([v for _, v in data912.sin_picos(self.puntos([50, 51, 5, 52, 53]))], [50, 51, 52, 53])
        self.assertEqual([v for _, v in data912.sin_picos(self.puntos([50, 62, 63, 61]))], [50, 62, 63, 61])

    def test_una_historia_que_falla_no_detiene_a_las_demas(self):
        base = conexion.abrir(":memory:")

        def historia(ticker, *_args, **_kwargs):
            if ticker == "AL30":
                raise http.ErrorFuente("caída")
            return self.puntos([50, 51])

        otras = (
            "yahoo",
            "bcra",
            "riesgo_pais",
            "dolar_historico",
            "dolares_hoy",
            "en_vivo",
            "ccl_implicito",
            "letras",
            "plazos_fijos",
            "caucion",
        )
        with mock.patch.multiple(
            ingesta,
            historia_bono=historia,
            fci=lambda *a, **k: {},
            fci_cerca_de=lambda *a, **k: {},
            **{n: lambda *a, **k: None for n in otras},
        ):
            estado = ingesta.actualizar(
                RepositorioSQLite(base), config("universo"), config("bonos"), hoy_actual(), log=lambda _: None
            )
        self.assertEqual(len(repositorios.leer_serie(base, "bono:GD30")), 2)
        self.assertFalse(repositorios.leer_serie(base, "bono:AL30"))
        self.assertIn("data912 historia AL30", [e["fuente"] for e in estado if not e["ok"]])


if __name__ == "__main__":
    unittest.main()
