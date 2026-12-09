"""Pruebas de integración de adaptadores SDK, pasarela unificada e informe mensual simulado."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.ia import (
    AdaptadorClaude,
    AdaptadorGemini,
    AdaptadorOpenAI,
    PasarelaUnificada,
    ProveedorSimulado,
    construir_pasarela,
)
from inversor.adaptadores.secretos.almacen_windows import AlmacenCredenciales, verificar_backend_windows
from inversor.api import dependencias as deps
from inversor.aplicacion.modelos_ia import Mensaje, Nivel, PedidoLLM, TipoTarea
from inversor.config.carga import config as cargar_config
from inversor.config.modelos_ia import ConfigIA

from tests import base_de_prueba

URL_REAL = "https://www.bcra.gob.ar/nota"
CLAVE = "sk-clave-de-prueba-1234567890"


class MemoriaKeyring:
    def __init__(self) -> None:
        self.datos: dict[tuple[str, str], str] = {}

    def get_password(self, service: str, username: str) -> str | None:
        return self.datos.get((service, username))

    def set_password(self, service: str, username: str, password: str) -> None:
        self.datos[(service, username)] = password

    def delete_password(self, service: str, username: str) -> None:
        self.datos.pop((service, username), None)


class ClienteInformeLegadoSimulado:
    """Cliente con `.conversar` para probar `correr_mensual(..., ia=True)` sin red."""

    id = "gemini"
    nombre = "Gemini Simulado"

    def conversar(self, sistema, mensaje, herramienta, esquema, esfuerzo, buscar, ajustes, uso_raw, urls_raw):
        uso_raw["entrada"] += 100
        uso_raw["salida"] += 40
        if buscar:
            uso_raw["busquedas"] += 1
            urls_raw[URL_REAL + "?utm_source=test"] = "bcra.gob.ar"
        entregas = {
            "entregar_informe": {
                "ultimo_mes": "El riesgo país está estable.",
                "ultimo_anio": "Año moderado.",
                "claves": [],
                "riesgos": [],
                "fuentes": [URL_REAL],
            },
            "proponer": {"ajustes": [], "razonamiento": [], "riesgos": []},
            "revisar": {"veredicto": "aprobar", "objeciones": []},
            "redactar": {
                "resumen": ["Mes tranquilo."],
                "argentina_mes": "Mes tranquilo.",
                "argentina_anio": "Año moderado.",
                "mundo_mes": "Mercados estables.",
                "mundo_anio": "Año moderado.",
                "por_que": [],
                "que_vigilar": [],
            },
            "verificar": {"correcto": True, "problemas": []},
            "explicar": {"parrafos": ["Se diferencian en la proporción de renta variable."]},
        }
        return entregas[herramienta]


class AdaptadoresSDKIntegracion(unittest.TestCase):
    def test_openai_gemini_claude_sin_red(self):
        pedido = PedidoLLM(
            tarea=TipoTarea.REDACTOR,
            mensajes=[Mensaje(rol="usuario", texto="Resumen breve")],
            esquema={"type": "object", "properties": {"resumen": {"type": "string"}}},
            buscar=True,
        )

        # OpenAI
        oa_cap = {}
        oa = AdaptadorOpenAI(
            CLAVE,
            cliente_fabrica=lambda **kw: SimpleNamespace(
                responses=SimpleNamespace(
                    create=lambda **k: (
                        oa_cap.update(k)
                        or SimpleNamespace(
                            status="completed",
                            output=[],
                            output_text='{"resumen": "OK OpenAI"}',
                            usage=SimpleNamespace(input_tokens=50, output_tokens=20),
                        )
                    )
                )
            ),
        )
        r_oa = oa.generar("gpt-6.2-sol", pedido, 20.0)
        self.assertIs(oa_cap["store"], False)
        self.assertEqual(r_oa.datos, {"resumen": "OK OpenAI"})

        # Gemini
        gem = AdaptadorGemini(
            "AIzaPruebaIntegracion1234",
            cliente_fabrica=lambda **kw: SimpleNamespace(
                models=SimpleNamespace(
                    generate_content=lambda **k: SimpleNamespace(
                        text='{"resumen": "OK Gemini"}',
                        parsed={"resumen": "OK Gemini"},
                        prompt_feedback=None,
                        candidates=[],
                        usage_metadata=SimpleNamespace(prompt_token_count=30, candidates_token_count=10),
                    )
                )
            ),
        )
        r_gem = gem.generar("gemini-4-hydrogen", pedido, 20.0)
        self.assertEqual(r_gem.datos, {"resumen": "OK Gemini"})

        # Claude
        cla_cap = {}
        cla = AdaptadorClaude(
            "sk-ant-prueba-integracion-1234",
            cliente_fabrica=lambda **kw: SimpleNamespace(
                messages=SimpleNamespace(
                    create=lambda **k: (
                        cla_cap.update(k)
                        or SimpleNamespace(
                            stop_reason="end_turn",
                            content=[
                                SimpleNamespace(
                                    type="tool_use", name="entregar_resultado", input={"resumen": "OK Claude"}
                                )
                            ],
                            usage=SimpleNamespace(input_tokens=40, output_tokens=15),
                        )
                    )
                )
            ),
        )
        r_cla = cla.generar("claude-opus-5-5", pedido, 20.0)
        self.assertNotIn("betas", cla_cap)
        self.assertEqual(r_cla.datos, {"resumen": "OK Claude"})


class AlmacenYPasarelaIntegracion(unittest.TestCase):
    def test_construir_pasarela_prioriza_almacen_sobre_entorno_y_no_filtra_clave(self):
        with tempfile.TemporaryDirectory() as tmp:
            bd = Path(tmp) / "ia.db"
            RepositorioSQLite.abrir(bd).cerrar()
            almacen = AlmacenCredenciales(backend=MemoriaKeyring())
            almacen.guardar_clave_ia("openai", "sk-desde-almacen-99999")

            cfg_raw = cargar_config("ia")
            cfg_raw["proveedores"]["openai"]["activo"] = True
            cfg_raw["proveedores"]["openai"]["modelos"] = {
                "gpt-6.2-sol": {
                    "id": "gpt-6.2-sol",
                    "precios": {
                        "paid_tier": {
                            "entrada_usd_por_millon": "2.50",
                            "salida_usd_por_millon": "10.00",
                            "fuente": {"fuente": "OpenAI", "referencia": "test", "metodo": "manual"},
                        }
                    },
                }
            }
            cfg = ConfigIA.model_validate(cfg_raw)

            with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-desde-entorno-12345"}, clear=True):
                pas = construir_pasarela(cfg, almacen, lambda: RepositorioSQLite.abrir(bd))
                estados = {e.proveedor: e for e in pas.estado()}
            self.assertEqual(estados["openai"].origen_clave, "almacen")
            self.assertEqual(estados["openai"].estado, "listo")
            serializado = json.dumps([e.model_dump(mode="json") for e in estados.values()])
            self.assertNotIn("sk-desde-almacen-99999", serializado)
            self.assertNotIn("sk-desde-entorno-12345", serializado)

    def test_win_vault_keyring_es_backend_explicito(self):
        self.assertEqual(type(verificar_backend_windows()).__name__, "WinVaultKeyring")


class InformeCompleto(unittest.TestCase):
    def test_el_informe_sale_con_cliente_simulado_y_quita_utm(self):
        datos = deps.correr_mensual(
            RepositorioSQLite(base_de_prueba.crear()),
            ia=True,
            actualizar_datos=False,
            log=lambda _: None,
            cliente=ClienteInformeLegadoSimulado(),
            guardar=True,
        )
        analisis = datos["analisis_ia"]
        self.assertEqual(analisis["estado"], "completo")
        secciones = {s["seccion"]: s for s in analisis["secciones"]}
        self.assertEqual(list(secciones["argentina"]["fuentes"].keys()), [URL_REAL])
        self.assertTrue(secciones["planes"]["contenido"]["parrafos"])

    def test_sin_clave_queda_la_recomendacion_por_reglas(self):
        cfg_raw = cargar_config("ia")
        cfg_raw["proveedores"]["gemini"]["activo"] = True
        cfg = ConfigIA.model_validate(cfg_raw)
        with tempfile.TemporaryDirectory() as tmp:
            bd = Path(tmp) / "reglas.db"
            RepositorioSQLite.abrir(bd).cerrar()
            pas = PasarelaUnificada(
                config=cfg,
                proveedores={"gemini": ProveedorSimulado("gemini", nivel=Nivel.GRATUITO)},
                claves={},
                repo_factory=lambda: RepositorioSQLite.abrir(bd),
            )
            with (
                mock.patch.dict(os.environ, {}, clear=True),
                mock.patch.object(deps, "crear_pasarela_ia", return_value=pas),
            ):
                datos = deps.correr_mensual(
                    RepositorioSQLite(base_de_prueba.crear()),
                    ia=True,
                    proveedor="gemini",
                    actualizar_datos=False,
                    log=lambda _: None,
                    guardar=True,
                )
        self.assertTrue(datos["recomendacion"]["filas"])
        self.assertEqual(datos["estado"], "ok")
        self.assertEqual(datos["analisis_ia"]["estado"], "fallido")


if __name__ == "__main__":
    unittest.main()
