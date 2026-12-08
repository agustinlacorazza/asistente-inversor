import copy
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from inversor import comun, db, fuentes, ingesta, planes_config


class Configuracion(unittest.TestCase):
    def test_la_del_proyecto_es_valida_y_no_inventa_prima_ni_costos(self):
        datos = comun.config("planes")
        self.assertEqual(planes_config.validar(datos), [])
        if datos["prima_acciones"]["valor_anual_pct"] is not None:
            self.assertTrue(datos["prima_acciones"]["fuente"] and datos["prima_acciones"]["fecha"])

    def test_errores_en_espaniol(self):
        datos = copy.deepcopy(comun.config("planes"))
        datos["prima_acciones"] = {"valor_anual_pct": 4, "fuente": None, "fecha": None}
        datos["perfiles"]["alto"]["limites"]["cripto"] = 500
        errores = " ".join(planes_config.validar(datos))
        self.assertIn("fuente", errores)
        self.assertIn("cripto", errores)
        self.assertTrue(planes_config.validar({}))

    def test_lo_del_usuario_va_encima_y_la_referencia_se_reemplaza(self):
        with tempfile.TemporaryDirectory() as carpeta:
            (Path(carpeta) / "planes_usuario.json").write_text(
                '{"perfiles": {"moderado": {"referencia": {"SPY": 100}}}, "robustez_pp": 0.5}', encoding="utf-8"
            )
            with mock.patch.object(comun, "DATOS", Path(carpeta)):
                datos = planes_config.cargar()
        self.assertEqual(datos["perfiles"]["moderado"]["referencia"], {"SPY": 100})
        self.assertEqual(datos["robustez_pp"], 0.5)
        self.assertIn("limites", datos["perfiles"]["moderado"])


class HistoriaDeBonos(unittest.TestCase):
    def puntos(self, valores):
        return [(date(2024, 1, 1) + timedelta(days=i), v) for i, v in enumerate(valores)]

    def test_saca_los_picos_aislados_y_conserva_los_saltos_que_quedan(self):
        self.assertEqual([v for _, v in fuentes.sin_picos(self.puntos([50, 51, 5, 52, 53]))], [50, 51, 52, 53])
        self.assertEqual([v for _, v in fuentes.sin_picos(self.puntos([50, 62, 63, 61]))], [50, 62, 63, 61])

    def test_una_historia_que_falla_no_detiene_a_las_demas(self):
        base = db.abrir(":memory:")

        def historia(ticker):
            if ticker == "AL30":
                raise fuentes.ErrorFuente("caída")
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
            fuentes,
            historia_bono=historia,
            fci=lambda *a: {},
            fci_cerca_de=lambda *a: {},
            **{n: lambda *a: None for n in otras},
        ):
            estado = ingesta.actualizar(base, log=lambda _: None)
        self.assertEqual(len(db.leer_serie(base, "bono:GD30")), 2)
        self.assertFalse(db.leer_serie(base, "bono:AL30"))
        self.assertIn("data912 historia AL30", [e["fuente"] for e in estado if not e["ok"]])


if __name__ == "__main__":
    unittest.main()
