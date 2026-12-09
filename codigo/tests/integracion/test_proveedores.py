"""OpenAI y Gemini con un transporte simulado: no hay llamadas reales ni gasto."""

import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.ia import proveedores
from inversor.adaptadores.secretos import boveda as secretos
from inversor.api import dependencias as deps
from inversor.aplicacion import ia as agentes
from inversor.config.carga import perfil as cargar_perfil

from tests import base_de_prueba
from tests.unidad.test_secretos import cifrador_falso

URL_REAL = "https://www.bcra.gob.ar/nota"
CLAVE = "sk-clave-de-prueba-1234567890"

ENTREGAS = {
    "entregar_informe": {
        "ultimo_mes": "El riesgo país está en {{ar.riesgo.valor}}.",
        "ultimo_anio": "Año movido.",
        "claves": [],
        "riesgos": [],
        "fuentes": [URL_REAL, "https://inventada.example/x"],
    },
    "proponer": {"ajustes": [], "razonamiento": [], "riesgos": []},
    "revisar": {"veredicto": "aprobar", "objeciones": []},
    "redactar": {
        "resumen": ["Mes tranquilo."],
        "argentina_mes": "Mes tranquilo.",
        "argentina_anio": "Año de cambios.",
        "mundo_mes": "Mercados nerviosos.",
        "mundo_anio": "Año movido.",
        "por_que": [],
        "que_vigilar": [],
    },
    "verificar": {"correcto": True, "problemas": []},
    "explicar": {"parrafos": ["Se diferencian en el riesgo que toman."]},
}


def llamada_openai(nombre, datos):
    return {"type": "function_call", "name": nombre, "call_id": "c1", "arguments": json.dumps(datos)}


def respuesta_openai(salida, **extra):
    return {"status": "completed", "output": salida, "usage": {"input_tokens": 1000, "output_tokens": 200}, **extra}


class OpenAIFalso:
    """Imita POST /v1/responses."""

    def __init__(self):
        self.pedidos, self.cerrojo = [], threading.Lock()

    def __call__(self, url, cabeceras, cuerpo):
        with self.cerrojo:
            self.pedidos.append((url, cabeceras, json.loads(json.dumps(cuerpo))))
        nombre = cuerpo["tools"][-1]["name"]
        salida = [llamada_openai(nombre, ENTREGAS[nombre])]
        if cuerpo["tools"][0]["type"] == "web_search":
            salida.insert(
                0,
                {
                    "type": "web_search_call",
                    "status": "completed",
                    "action": {
                        "type": "search",
                        "query": "riesgo país",
                        "sources": [{"type": "url", "url": URL_REAL + "?utm_source=openai"}],
                    },
                },
            )
        return respuesta_openai(salida)


def candidato(partes, motivo="STOP", **extra):
    return {
        "candidates": [{"content": {"role": "model", "parts": partes}, "finishReason": motivo, **extra}],
        "usageMetadata": {
            "promptTokenCount": 900,
            "toolUsePromptTokenCount": 100,
            "candidatesTokenCount": 150,
            "thoughtsTokenCount": 50,
        },
    }


class GeminiFalso:
    """Imita generateContent: la búsqueda y la entrega van en pedidos separados."""

    def __init__(self):
        self.pedidos, self.cerrojo = [], threading.Lock()

    def __call__(self, url, cabeceras, cuerpo):
        with self.cerrojo:
            self.pedidos.append((url, cabeceras, json.loads(json.dumps(cuerpo))))
        if "googleSearch" in cuerpo["tools"][0]:
            return candidato(
                [{"text": "pensando", "thought": True}, {"text": "El riesgo país bajó."}],
                groundingMetadata={
                    "webSearchQueries": ["riesgo país"],
                    "groundingChunks": [{"web": {"uri": URL_REAL, "title": "bcra.gob.ar"}}],
                },
            )
        nombre = cuerpo["tools"][0]["functionDeclarations"][0]["name"]
        return candidato([{"functionCall": {"name": nombre, "args": ENTREGAS[nombre]}, "thoughtSignature": "x"}])


def pedir(cliente, herramienta="entregar_informe", buscar=True):
    perfil = cargar_perfil()
    ajustes = proveedores.ajustes(perfil["ia"], cliente.id)
    sesion = agentes.Sesion(cliente, ajustes)
    return sesion, sesion.pedir("rol", "Eres un analista.", "Datos", herramienta, "high", buscar)


class OpenAI(unittest.TestCase):
    def test_arma_el_pedido_y_junta_las_fuentes(self):
        falso = OpenAIFalso()
        sesion, entrega = pedir(proveedores.OpenAI(CLAVE, falso))
        self.assertEqual(entrega["ultimo_anio"], "Año movido.")
        url, cabeceras, cuerpo = falso.pedidos[0]
        self.assertEqual(url, "https://api.openai.com/v1/responses")
        self.assertEqual(cabeceras["Authorization"], f"Bearer {CLAVE}")
        self.assertNotIn(CLAVE, json.dumps(cuerpo))
        self.assertIs(cuerpo["store"], False)
        self.assertEqual(cuerpo["reasoning"], {"effort": "high"})
        self.assertEqual(cuerpo["tools"][0]["filters"]["allowed_domains"], cargar_perfil()["ia"]["dominios"])
        self.assertEqual(cuerpo["max_tool_calls"], cargar_perfil()["ia"]["busquedas_por_analista"])
        self.assertTrue(cuerpo["tools"][1]["strict"])
        self.assertEqual(set(sesion.urls), {URL_REAL})  # sin el agregado de seguimiento
        self.assertEqual(sesion.registro[0]["busquedas"], 1)
        self.assertEqual((sesion.registro[0]["entrada"], sesion.registro[0]["salida"]), (1000, 200))
        self.assertGreater(sesion.costo(), 0)

    def test_si_contesta_con_texto_vuelve_a_pedir_con_el_historial(self):
        vistos = []
        pensamiento = {"type": "reasoning", "encrypted_content": "abc", "summary": []}

        def falso(url, cabeceras, cuerpo):
            vistos.append(json.loads(json.dumps(cuerpo)))
            if len(vistos) == 1:
                return respuesta_openai(
                    [
                        pensamiento,
                        {
                            "type": "message",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": "Listo."}],
                        },
                    ]
                )
            return respuesta_openai([llamada_openai("verificar", ENTREGAS["verificar"])])

        sesion, entrega = pedir(proveedores.OpenAI(CLAVE, falso), "verificar", buscar=False)
        self.assertTrue(entrega["correcto"])
        self.assertEqual(vistos[1]["input"][1], pensamiento)  # el razonamiento vuelve igual
        self.assertEqual(vistos[1]["input"][-1]["role"], "user")
        self.assertEqual(sesion.registro[0]["entrada"], 2000)

    def test_respuesta_cortada_o_rechazada_es_un_error_y_se_cobra_igual(self):
        casos = (
            respuesta_openai([], status="incomplete", incomplete_details={"reason": "max_output_tokens"}),
            respuesta_openai([{"type": "message", "content": [{"type": "refusal", "refusal": "No."}]}]),
            respuesta_openai([], status="failed", error={"message": "se cayó"}),
        )
        for respuesta in casos:
            cliente = proveedores.OpenAI(CLAVE, lambda *a, r=respuesta: r)
            ajustes = proveedores.ajustes(cargar_perfil()["ia"], "openai")
            sesion = agentes.Sesion(cliente, ajustes)
            with self.assertRaises(proveedores.ErrorIA):
                sesion.pedir("rol", "s", "m", "verificar")
            self.assertEqual(sesion.registro[0]["entrada"], 1000)


class Gemini(unittest.TestCase):
    def test_busca_primero_y_entrega_despues(self):
        falso = GeminiFalso()
        sesion, entrega = pedir(proveedores.Gemini(CLAVE, falso))
        self.assertEqual(entrega["ultimo_anio"], "Año movido.")
        self.assertEqual(len(falso.pedidos), 2)
        url, cabeceras, busqueda = falso.pedidos[0]
        modelo = cargar_perfil()["ia"]["gemini"]["modelo"]
        self.assertEqual(url, f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent")
        self.assertEqual(cabeceras["x-goog-api-key"], CLAVE)
        self.assertNotIn(CLAVE, url)
        self.assertEqual(busqueda["tools"], [{"googleSearch": {}}])
        entregar = falso.pedidos[1][2]
        declaracion = entregar["tools"][0]["functionDeclarations"][0]
        self.assertIn("parametersJsonSchema", declaracion)
        self.assertEqual(entregar["toolConfig"]["functionCallingConfig"]["mode"], "ANY")
        self.assertEqual(entregar["generationConfig"]["thinkingConfig"], {"thinkingLevel": "high"})
        texto = entregar["contents"][0]["parts"][0]["text"]
        self.assertIn("El riesgo país bajó.", texto)
        self.assertIn("bcra.gob.ar", texto)
        self.assertNotIn("pensando", texto)
        self.assertEqual(sesion.urls, {URL_REAL: "bcra.gob.ar"})
        self.assertEqual(entrega["fuentes"], [URL_REAL])  # las pone el código, no el modelo
        self.assertEqual(sesion.registro[0]["entrada"], 2000)
        self.assertEqual(sesion.registro[0]["salida"], 400)
        self.assertEqual(sesion.registro[0]["busquedas"], 1)

    def test_bloqueos_y_cortes_son_errores(self):
        casos = ({"promptFeedback": {"blockReason": "SAFETY"}}, candidato([], "MAX_TOKENS"), candidato([], "SAFETY"))
        for respuesta in casos:
            with self.assertRaises(proveedores.ErrorIA):
                pedir(proveedores.Gemini(CLAVE, lambda *a, r=respuesta: r), "verificar", buscar=False)

    def test_si_no_llama_a_la_funcion_reintenta_y_despues_falla(self):
        vistos = []

        def falso(url, cabeceras, cuerpo):
            vistos.append(cuerpo)
            return candidato([{"text": "no sé"}])

        with self.assertRaises(proveedores.ErrorIA):
            pedir(proveedores.Gemini(CLAVE, falso), "verificar", buscar=False)
        self.assertEqual(len(vistos), 3)


def error_http(codigo, mensaje, cabeceras=None):
    cuerpo = io.BytesIO(json.dumps({"error": {"message": mensaje}}).encode("utf-8"))
    return urllib.error.HTTPError("https://api.openai.com/v1/responses", codigo, "x", cabeceras or {}, cuerpo)


class Transporte(unittest.TestCase):
    def test_la_clave_rechazada_no_aparece_en_el_mensaje(self):
        with mock.patch(
            "urllib.request.urlopen", side_effect=error_http(401, "Incorrect API key provided: sk-clav***7890")
        ):
            with self.assertRaises(proveedores.ErrorIA) as e:
                proveedores.enviar_https(
                    "https://api.openai.com/v1/responses", {"Authorization": f"Bearer {CLAVE}"}, {}
                )
        self.assertNotIn("sk-", str(e.exception))
        self.assertIn("clave", str(e.exception))

    def test_otros_errores_muestran_el_motivo_sin_la_clave(self):
        with mock.patch("urllib.request.urlopen", side_effect=error_http(400, f"modelo desconocido {CLAVE}")):
            with self.assertRaises(proveedores.ErrorIA) as e:
                proveedores.enviar_https(
                    "https://api.openai.com/v1/responses", {"Authorization": f"Bearer {CLAVE}"}, {}
                )
        self.assertIn("modelo desconocido", str(e.exception))
        self.assertNotIn(CLAVE, str(e.exception))

    def test_reintenta_cuando_hay_que_esperar(self):
        buena = mock.MagicMock()
        buena.__enter__.return_value.read.return_value = b'{"ok": true}'
        esperas = []
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=[error_http(429, "despacio", {"Retry-After": "3"}), error_http(503, "x"), buena],
        ):
            r = proveedores.enviar_https("https://x.example", {}, {}, dormir=esperas.append)
        self.assertEqual(r, {"ok": True})
        self.assertEqual(esperas, [3.0, 20])

    def test_la_clave_no_viaja_en_redirecciones(self):
        buena = mock.MagicMock()
        buena.__enter__.return_value.read.return_value = b"{}"
        with mock.patch("urllib.request.urlopen", return_value=buena) as abrir:
            proveedores.enviar_https("https://x.example", {"x-goog-api-key": CLAVE}, {})
        pedido = abrir.call_args.args[0]
        self.assertNotIn(CLAVE, pedido.headers.values())
        self.assertIn(CLAVE, pedido.unredirected_hdrs.values())


class Eleccion(unittest.TestCase):
    def test_ajustes_por_proveedor(self):
        ia = cargar_perfil()["ia"]
        self.assertEqual(proveedores.ajustes(ia)["proveedor"], "claude")
        self.assertEqual(proveedores.ajustes(ia, "openai")["modelo"], ia["openai"]["modelo"])
        self.assertEqual(proveedores.ajustes(ia, "gemini")["precios"], ia["gemini"]["precios"])
        self.assertEqual(proveedores.ajustes(ia, "gemini")["dominios"], ia["dominios"])
        with self.assertRaises(proveedores.ErrorIA):
            proveedores.ajustes(ia, "otro")

    def test_sin_clave_avisa_cual_variable_falta(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(proveedores.ErrorIA) as e:
                proveedores.crear("openai")
        self.assertIn("OPENAI_API_KEY", str(e.exception))

    def test_el_estado_dice_si_esta_la_clave_pero_no_la_muestra(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": CLAVE}, clear=True):
            estado = proveedores.estado(cargar_perfil()["ia"])
        self.assertEqual(estado["proveedor"], "claude")
        listos = {o["id"]: o["listo"] for o in estado["opciones"]}
        self.assertTrue(listos["gemini"])
        self.assertFalse(listos["openai"])
        self.assertNotIn(CLAVE, json.dumps(estado))


class InformeCompleto(unittest.TestCase):
    def _correr(self, cliente):
        return deps.correr_mensual(
            RepositorioSQLite(base_de_prueba.crear()),
            ia=True,
            actualizar_datos=False,
            log=lambda _: None,
            cliente=cliente,
            guardar=True,
        )

    def test_el_informe_sale_con_openai_y_con_gemini(self):
        for cliente, nombre in (
            (proveedores.OpenAI(CLAVE, OpenAIFalso()), "OpenAI"),
            (proveedores.Gemini(CLAVE, GeminiFalso()), "Gemini"),
        ):
            datos = self._correr(cliente)
            self.assertIsNone(datos["ia"])
            analisis = datos["analisis_ia"]
            self.assertEqual(analisis["estado"], "completo")
            self.assertEqual(analisis["proveedor"], cliente.id)
            self.assertEqual(analisis["modelo"], cargar_perfil()["ia"][cliente.id]["modelo"])
            secciones = {s["seccion"]: s for s in analisis["secciones"]}
            self.assertEqual(list(secciones["argentina"]["fuentes"].keys()), [URL_REAL])
            if nombre == "Gemini":
                self.assertEqual(secciones["argentina"]["fuentes"][URL_REAL], "bcra.gob.ar")
            self.assertGreater(float(analisis["costo_usd"]), 0)
            self.assertTrue(secciones["planes"]["contenido"]["parrafos"])
            self.assertNotIn(CLAVE, json.dumps(datos, ensure_ascii=False, default=str))

    def test_sin_clave_queda_la_recomendacion_por_reglas(self):
        with mock.patch.dict(os.environ, {}, clear=True):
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
        self.assertTrue(any("GEMINI_API_KEY" in (s.get("motivo") or "") for s in datos["analisis_ia"]["secciones"]))


class PruebaConexionYBoveda(unittest.TestCase):
    def _respuesta(self, objeto):
        crudo = json.dumps(objeto).encode("utf-8")
        r = mock.MagicMock()
        r.__enter__.return_value.read.return_value = crudo
        return r

    def test_probar_openai_gemini_y_claude_sin_filtrar_clave(self):
        ia = cargar_perfil()["ia"]
        pedidos = []

        def abrir(pedido, timeout=None):
            pedidos.append((pedido, timeout))
            if "openai.com" in pedido.full_url:
                return self._respuesta({"data": [{"id": ia["openai"]["modelo"]}]})
            if "googleapis.com" in pedido.full_url:
                return self._respuesta({"models": [{"name": f"models/{ia['gemini']['modelo']}"}]})
            return self._respuesta({"data": [{"id": "otro-modelo"}]})

        r_openai = proveedores.probar("openai", CLAVE, ia, abrir=abrir)
        r_gemini = proveedores.probar("gemini", "AIza-prueba-99", ia, abrir=abrir)
        with mock.patch("importlib.util.find_spec", return_value=object()):
            r_claude = proveedores.probar("claude", "sk-ant-prueba-99", ia, abrir=abrir)

        self.assertTrue(r_openai["ok"])
        self.assertEqual(r_openai["aviso"], "")
        self.assertTrue(r_gemini["ok"])
        self.assertEqual(r_gemini["aviso"], "")
        self.assertTrue(r_claude["ok"])
        self.assertIn(ia["modelo"], r_claude["aviso"])

        (p_o, _), (p_g, _), (p_c, _) = pedidos
        self.assertEqual(p_o.full_url, "https://api.openai.com/v1/models")
        self.assertEqual(p_o.unredirected_hdrs["Authorization"], f"Bearer {CLAVE}")
        self.assertNotIn(CLAVE, p_o.headers.values())
        self.assertEqual(p_g.full_url, "https://generativelanguage.googleapis.com/v1beta/models")
        self.assertEqual(p_g.unredirected_hdrs["X-goog-api-key"], "AIza-prueba-99")
        self.assertEqual(p_c.full_url, "https://api.anthropic.com/v1/models")
        self.assertEqual(p_c.unredirected_hdrs["X-api-key"], "sk-ant-prueba-99")
        self.assertEqual(p_c.unredirected_hdrs["Anthropic-version"], "2023-06-01")

    def test_probar_rechaza_401_y_sanea_errores_con_clave(self):
        ia = cargar_perfil()["ia"]
        for codigo in (401, 500):
            err = urllib.error.HTTPError(
                "https://api.openai.com/v1/models",
                codigo,
                "err",
                {},
                io.BytesIO(json.dumps({"error": {"message": f"clave invalida {CLAVE}"}}).encode("utf-8")),
            )
            with self.assertRaises(proveedores.ErrorIA) as ctx:
                proveedores.probar("openai", CLAVE, ia, abrir=lambda *a, **k: (_ for _ in ()).throw(err))
            self.assertNotIn(CLAVE, str(ctx.exception))

    def test_claude_usa_clave_explicita_y_sin_clave_no_figura_listo(self):
        ia = cargar_perfil()["ia"]
        with tempfile.TemporaryDirectory() as tmp:
            p, d = cifrador_falso()
            boveda = secretos.Boveda("ia", carpeta=Path(tmp), proteger=p, desproteger=d, iteraciones=1000)
            with mock.patch.object(secretos, "BOVEDA_IA", boveda), mock.patch.dict(os.environ, {}, clear=True):
                with mock.patch("importlib.util.find_spec", return_value=object()):
                    est = proveedores.estado(ia)
                claude = next(o for o in est["opciones"] if o["id"] == "claude")
                self.assertTrue(claude["listo"])
                self.assertEqual(claude["origen"], "sesion_ant")
                self.assertEqual(claude["aviso"], "Sesión de la herramienta ant")

                boveda.crear({"claude": "sk-ant-boveda"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
                falso_mod = mock.MagicMock()
                with mock.patch.dict("sys.modules", {"anthropic": falso_mod}):
                    proveedores.crear("claude")
                falso_mod.Anthropic.assert_called_once_with(api_key="sk-ant-boveda")

                with mock.patch("importlib.util.find_spec", return_value=None):
                    est_sin_pkg = proveedores.estado(ia)
                    r = proveedores.probar(
                        "claude",
                        "sk-ant-boveda",
                        ia,
                        abrir=lambda *a, **k: self._respuesta({"data": [{"id": ia["modelo"]}]}),
                    )
                claude_sin_pkg = next(o for o in est_sin_pkg["opciones"] if o["id"] == "claude")
                self.assertFalse(claude_sin_pkg["listo"])
                self.assertEqual(claude_sin_pkg["origen"], "guardada")
                self.assertIn("anthropic", claude_sin_pkg["aviso"])
                self.assertTrue(r["ok"])
                self.assertIn("anthropic", r["aviso"])

    def test_correccion_e0_claude_credenciales(self):
        ia = cargar_perfil()["ia"]
        with tempfile.TemporaryDirectory() as tmp:
            p, d = cifrador_falso()
            boveda = secretos.Boveda("ia", carpeta=Path(tmp), proteger=p, desproteger=d, iteraciones=1000)
            falso_mod = mock.MagicMock()
            with (
                mock.patch.object(secretos, "BOVEDA_IA", boveda),
                mock.patch.dict("sys.modules", {"anthropic": falso_mod}),
            ):
                # 1. Sin clave ni token: usa sesión de `ant` sin argumentos
                with (
                    mock.patch.dict(os.environ, {}, clear=True),
                    mock.patch("importlib.util.find_spec", return_value=object()),
                ):
                    proveedores.crear("claude")
                    falso_mod.Anthropic.assert_called_with()
                    est = proveedores.estado(ia)
                    claude = next(o for o in est["opciones"] if o["id"] == "claude")
                    self.assertTrue(claude["listo"])
                    self.assertEqual(claude["origen"], "sesion_ant")
                    self.assertEqual(claude["aviso"], "Sesión de la herramienta ant")

                # 2. ANTHROPIC_AUTH_TOKEN se manda como auth_token (no api_key)
                falso_mod.Anthropic.reset_mock()
                with (
                    mock.patch.dict(os.environ, {"ANTHROPIC_AUTH_TOKEN": "tok-ant-123"}, clear=True),
                    mock.patch("importlib.util.find_spec", return_value=object()),
                ):
                    proveedores.crear("claude")
                    falso_mod.Anthropic.assert_called_once_with(auth_token="tok-ant-123")
                    est = proveedores.estado(ia)
                    claude = next(o for o in est["opciones"] if o["id"] == "claude")
                    self.assertTrue(claude["listo"])
                    self.assertEqual(claude["origen"], "entorno")

                # 3. ANTHROPIC_API_KEY tiene prioridad sobre AUTH_TOKEN y se manda como api_key
                falso_mod.Anthropic.reset_mock()
                with mock.patch.dict(
                    os.environ, {"ANTHROPIC_API_KEY": "sk-ant-env", "ANTHROPIC_AUTH_TOKEN": "tok"}, clear=True
                ):
                    proveedores.crear("claude")
                    falso_mod.Anthropic.assert_called_once_with(api_key="sk-ant-env")

    def test_boveda_tiene_prioridad_sobre_entorno_y_no_filtra_en_estado(self):
        ia = cargar_perfil()["ia"]
        with tempfile.TemporaryDirectory() as tmp:
            p, d = cifrador_falso()
            boveda = secretos.Boveda("ia", carpeta=Path(tmp), proteger=p, desproteger=d, iteraciones=1000)
            boveda.crear({"openai": "sk-desde-boveda"}, "pin-1234", ["P1?", "P2?"], ["R1", "R2"])
            with (
                mock.patch.object(secretos, "BOVEDA_IA", boveda),
                mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-desde-env"}, clear=True),
            ):
                self.assertEqual(proveedores.clave_activa("openai"), "sk-desde-boveda")
                est = proveedores.estado(ia)
            openai = next(o for o in est["opciones"] if o["id"] == "openai")
            self.assertTrue(openai["listo"])
            self.assertEqual(openai["origen"], "guardada")
            self.assertTrue(est["boveda"]["existe"])
            self.assertTrue(est["boveda"]["desbloqueada"])
            serializado = json.dumps(est)
            self.assertNotIn("sk-desde-boveda", serializado)
            self.assertNotIn("sk-desde-env", serializado)


if __name__ == "__main__":
    unittest.main()
