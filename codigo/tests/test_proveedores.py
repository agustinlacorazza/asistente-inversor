"""OpenAI y Gemini con un transporte simulado: no hay llamadas reales ni gasto."""
import io
import json
import os
import threading
import unittest
import urllib.error
from unittest import mock

from inversor import agentes, comun, pipeline, proveedores

from . import base_de_prueba

URL_REAL = "https://www.bcra.gob.ar/nota"
CLAVE = "sk-clave-de-prueba-1234567890"

ENTREGAS = {
    "entregar_informe": {"ultimo_mes": "El riesgo país está en {{ar.riesgo.valor}}.", "ultimo_anio": "Año movido.",
                         "claves": [], "riesgos": [], "fuentes": [URL_REAL, "https://inventada.example/x"]},
    "proponer": {"ajustes": [], "razonamiento": [], "riesgos": []},
    "revisar": {"veredicto": "aprobar", "objeciones": []},
    "redactar": {"resumen": ["Mes tranquilo."], "argentina_mes": "Mes tranquilo.", "argentina_anio": "Año de cambios.",
                 "mundo_mes": "Mercados nerviosos.", "mundo_anio": "Año movido.", "por_que": [], "que_vigilar": []},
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
            salida.insert(0, {"type": "web_search_call", "status": "completed",
                              "action": {"type": "search", "query": "riesgo país",
                                         "sources": [{"type": "url", "url": URL_REAL + "?utm_source=openai"}]}})
        return respuesta_openai(salida)


def candidato(partes, motivo="STOP", **extra):
    return {"candidates": [{"content": {"role": "model", "parts": partes}, "finishReason": motivo, **extra}],
            "usageMetadata": {"promptTokenCount": 900, "toolUsePromptTokenCount": 100, "candidatesTokenCount": 150,
                              "thoughtsTokenCount": 50}}


class GeminiFalso:
    """Imita generateContent: la búsqueda y la entrega van en pedidos separados."""

    def __init__(self):
        self.pedidos, self.cerrojo = [], threading.Lock()

    def __call__(self, url, cabeceras, cuerpo):
        with self.cerrojo:
            self.pedidos.append((url, cabeceras, json.loads(json.dumps(cuerpo))))
        if "googleSearch" in cuerpo["tools"][0]:
            return candidato([{"text": "pensando", "thought": True}, {"text": "El riesgo país bajó."}],
                             groundingMetadata={"webSearchQueries": ["riesgo país"],
                                                "groundingChunks": [{"web": {"uri": URL_REAL, "title": "bcra.gob.ar"}}]})
        nombre = cuerpo["tools"][0]["functionDeclarations"][0]["name"]
        return candidato([{"functionCall": {"name": nombre, "args": ENTREGAS[nombre]}, "thoughtSignature": "x"}])


def pedir(cliente, herramienta="entregar_informe", buscar=True):
    perfil = comun.perfil()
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
        self.assertEqual(cuerpo["tools"][0]["filters"]["allowed_domains"], comun.perfil()["ia"]["dominios"])
        self.assertEqual(cuerpo["max_tool_calls"], comun.perfil()["ia"]["busquedas_por_analista"])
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
                return respuesta_openai([pensamiento, {"type": "message", "role": "assistant",
                                                       "content": [{"type": "output_text", "text": "Listo."}]}])
            return respuesta_openai([llamada_openai("verificar", ENTREGAS["verificar"])])

        sesion, entrega = pedir(proveedores.OpenAI(CLAVE, falso), "verificar", buscar=False)
        self.assertTrue(entrega["correcto"])
        self.assertEqual(vistos[1]["input"][1], pensamiento)  # el razonamiento vuelve igual
        self.assertEqual(vistos[1]["input"][-1]["role"], "user")
        self.assertEqual(sesion.registro[0]["entrada"], 2000)

    def test_respuesta_cortada_o_rechazada_es_un_error_y_se_cobra_igual(self):
        casos = (respuesta_openai([], status="incomplete", incomplete_details={"reason": "max_output_tokens"}),
                 respuesta_openai([{"type": "message", "content": [{"type": "refusal", "refusal": "No."}]}]),
                 respuesta_openai([], status="failed", error={"message": "se cayó"}))
        for respuesta in casos:
            cliente = proveedores.OpenAI(CLAVE, lambda *a, r=respuesta: r)
            ajustes = proveedores.ajustes(comun.perfil()["ia"], "openai")
            sesion = agentes.Sesion(cliente, ajustes)
            with self.assertRaises(agentes.ErrorIA):
                sesion.pedir("rol", "s", "m", "verificar")
            self.assertEqual(sesion.registro[0]["entrada"], 1000)


class Gemini(unittest.TestCase):
    def test_busca_primero_y_entrega_despues(self):
        falso = GeminiFalso()
        sesion, entrega = pedir(proveedores.Gemini(CLAVE, falso))
        self.assertEqual(entrega["ultimo_anio"], "Año movido.")
        self.assertEqual(len(falso.pedidos), 2)
        url, cabeceras, busqueda = falso.pedidos[0]
        modelo = comun.perfil()["ia"]["gemini"]["modelo"]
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
            with self.assertRaises(agentes.ErrorIA):
                pedir(proveedores.Gemini(CLAVE, lambda *a, r=respuesta: r), "verificar", buscar=False)

    def test_si_no_llama_a_la_funcion_reintenta_y_despues_falla(self):
        vistos = []

        def falso(url, cabeceras, cuerpo):
            vistos.append(cuerpo)
            return candidato([{"text": "no sé"}])

        with self.assertRaises(agentes.ErrorIA):
            pedir(proveedores.Gemini(CLAVE, falso), "verificar", buscar=False)
        self.assertEqual(len(vistos), 3)


def error_http(codigo, mensaje, cabeceras=None):
    cuerpo = io.BytesIO(json.dumps({"error": {"message": mensaje}}).encode("utf-8"))
    return urllib.error.HTTPError("https://api.openai.com/v1/responses", codigo, "x", cabeceras or {}, cuerpo)


class Transporte(unittest.TestCase):
    def test_la_clave_rechazada_no_aparece_en_el_mensaje(self):
        with mock.patch("urllib.request.urlopen",
                        side_effect=error_http(401, "Incorrect API key provided: sk-clav***7890")):
            with self.assertRaises(agentes.ErrorIA) as e:
                proveedores.enviar_https("https://api.openai.com/v1/responses",
                                         {"Authorization": f"Bearer {CLAVE}"}, {})
        self.assertNotIn("sk-", str(e.exception))
        self.assertIn("clave", str(e.exception))

    def test_otros_errores_muestran_el_motivo_sin_la_clave(self):
        with mock.patch("urllib.request.urlopen", side_effect=error_http(400, f"modelo desconocido {CLAVE}")):
            with self.assertRaises(agentes.ErrorIA) as e:
                proveedores.enviar_https("https://api.openai.com/v1/responses",
                                         {"Authorization": f"Bearer {CLAVE}"}, {})
        self.assertIn("modelo desconocido", str(e.exception))
        self.assertNotIn(CLAVE, str(e.exception))

    def test_reintenta_cuando_hay_que_esperar(self):
        buena = mock.MagicMock()
        buena.__enter__.return_value.read.return_value = b'{"ok": true}'
        esperas = []
        with mock.patch("urllib.request.urlopen",
                        side_effect=[error_http(429, "despacio", {"Retry-After": "3"}), error_http(503, "x"), buena]):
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
        ia = comun.perfil()["ia"]
        self.assertEqual(proveedores.ajustes(ia)["proveedor"], "claude")
        self.assertEqual(proveedores.ajustes(ia, "openai")["modelo"], ia["openai"]["modelo"])
        self.assertEqual(proveedores.ajustes(ia, "gemini")["precios"], ia["gemini"]["precios"])
        self.assertEqual(proveedores.ajustes(ia, "gemini")["dominios"], ia["dominios"])
        with self.assertRaises(agentes.ErrorIA):
            proveedores.ajustes(ia, "otro")

    def test_sin_clave_avisa_cual_variable_falta(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(agentes.ErrorIA) as e:
                proveedores.crear("openai")
        self.assertIn("OPENAI_API_KEY", str(e.exception))

    def test_el_estado_dice_si_esta_la_clave_pero_no_la_muestra(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": CLAVE}, clear=True):
            estado = proveedores.estado(comun.perfil()["ia"])
        self.assertEqual(estado["proveedor"], "claude")
        listos = {o["id"]: o["listo"] for o in estado["opciones"]}
        self.assertTrue(listos["gemini"])
        self.assertFalse(listos["openai"])
        self.assertNotIn(CLAVE, json.dumps(estado))


class InformeCompleto(unittest.TestCase):
    def _correr(self, cliente):
        return pipeline.mensual(base_de_prueba.crear(), ia=True, actualizar=False, log=lambda _: None,
                                cliente=cliente, guardar=False)

    def test_el_informe_sale_con_openai_y_con_gemini(self):
        for cliente, nombre in ((proveedores.OpenAI(CLAVE, OpenAIFalso()), "OpenAI"),
                                (proveedores.Gemini(CLAVE, GeminiFalso()), "Gemini")):
            datos = self._correr(cliente)
            ia = datos["ia"]
            self.assertTrue(ia["texto"], ia["avisos"])
            self.assertEqual(ia["proveedor"], nombre)
            self.assertEqual(ia["modelo"], comun.perfil()["ia"][cliente.id]["modelo"])
            self.assertEqual(ia["fuentes"], [URL_REAL])
            self.assertEqual(ia["titulos"], {URL_REAL: "bcra.gob.ar"} if nombre == "Gemini" else {})
            self.assertGreater(ia["costo"], 0)
            self.assertTrue(datos["planes"]["explicacion"])
            self.assertNotIn(CLAVE, json.dumps(datos, ensure_ascii=False, default=str))

    def test_sin_clave_queda_la_recomendacion_por_reglas(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            datos = pipeline.mensual(base_de_prueba.crear(), ia=True, proveedor="gemini", actualizar=False,
                                     log=lambda _: None, guardar=False)
        self.assertTrue(datos["recomendacion"]["filas"])
        self.assertEqual(datos["estado"], "parcial")
        self.assertTrue(any("GEMINI_API_KEY" in a for a in datos["avisos"]))


if __name__ == "__main__":
    unittest.main()
