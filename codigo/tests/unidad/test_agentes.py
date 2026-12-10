"""La capa de IA con un cliente simulado: no hace llamadas reales ni gasta dinero."""

import json
import threading
import unittest
from types import SimpleNamespace as N

from inversor.adaptadores.base import RepositorioSQLite
from inversor.api import dependencias as deps
from inversor.aplicacion import ia as agentes
from inversor.config.carga import config as cargar_config
from inversor.dominio.cartera import asignacion as cartera

from tests import base_de_prueba

URL_REAL = "https://www.bcra.gob.ar/nota"


def mensaje(bloques, motivo="tool_use"):
    uso = N(
        input_tokens=1000,
        output_tokens=200,
        cache_creation_input_tokens=0,
        cache_read_input_tokens=0,
        server_tool_use=N(web_search_requests=1),
    )
    return N(content=bloques, stop_reason=motivo, usage=uso)


def entrega(nombre, datos):
    return N(type="tool_use", name=nombre, input=datos)


class Flujo:
    def __init__(self, respuesta):
        self.respuesta = respuesta

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.respuesta


class ClienteFalso:
    def __init__(self):
        self.pedidos, self.pausas = [], 0
        self.cerrojo = threading.Lock()
        self.beta = N(messages=N(stream=self.stream))

    def stream(self, **kw):
        with self.cerrojo:
            self.pedidos.append(kw)
            return Flujo(self.responder(kw))

    def responder(self, kw):
        herramienta = kw["tools"][-1]["name"]
        if herramienta == "entregar_informe":
            if self.pausas == 0:  # el servidor puede pausar a mitad de una búsqueda
                self.pausas += 1
                resultado = N(type="web_search_tool_result", content=[N(url=URL_REAL)])
                return mensaje([resultado], "pause_turn")
            return mensaje(
                [
                    entrega(
                        herramienta,
                        {
                            "ultimo_mes": "El riesgo país está en {{ar.riesgo.valor}}.",
                            "ultimo_anio": "Año movido.",
                            "claves": [],
                            "riesgos": [],
                            "fuentes": [URL_REAL, "https://inventada.example/x"],
                        },
                    )
                ]
            )
        if herramienta == "proponer":
            return mensaje(
                [
                    entrega(
                        herramienta,
                        {
                            "ajustes": [{"objetivo": "QQQ", "delta_pp": 50, "motivo": "Subir tecnología."}],
                            "razonamiento": [],
                            "riesgos": [],
                        },
                    )
                ]
            )
        if herramienta == "revisar":
            return mensaje([entrega(herramienta, {"veredicto": "observar", "objeciones": ["Mucha concentración."]})])
        if herramienta == "redactar":
            return mensaje(
                [
                    entrega(
                        herramienta,
                        {
                            "resumen": [
                                "El riesgo país está en {{ar.riesgo.valor}}.",
                                "Subió 45,3% sin fuente. Hay cautela.",
                            ],
                            "argentina_mes": "Dato falso {{no.existe}}. Mes tranquilo.",
                            "argentina_anio": "Año de cambios.",
                            "mundo_mes": "Mercados nerviosos.",
                            "mundo_anio": "La IA marcó el año.",
                            "por_que": [],
                            "que_vigilar": [],
                        },
                    )
                ]
            )
        if herramienta == "explicar":
            return mensaje(
                [
                    entrega(
                        herramienta,
                        {"parrafos": ["El plan moderado controla el riesgo a corto plazo."]},
                    )
                ]
            )
        return mensaje([entrega(herramienta, {"correcto": True, "problemas": []})])


class Marcas(unittest.TestCase):
    def test_reemplaza_marcas_y_quita_cifras_sin_respaldo(self):
        disponibles = {"a.b": ("923 puntos", "")}
        texto, malas = agentes.completar(
            "Está en {{a.b}}. Cayó 12% ayer. Cotiza US$ 40. En 2026 hubo cambios.", disponibles
        )
        self.assertEqual(texto, "Está en 923 puntos. En 2026 hubo cambios.")
        self.assertEqual(len(malas), 2)


class FlujoCompleto(unittest.TestCase):
    def test_informe_con_ia_simulada(self):
        repo = RepositorioSQLite(base_de_prueba.crear())
        cliente = ClienteFalso()
        datos = deps.correr_mensual(
            repo, ia=True, actualizar_datos=False, log=lambda _: None, cliente=cliente, guardar=True
        )
        # La corrida principal queda por reglas y sin bloque ia embebido (16 D-06, D-20)
        self.assertIsNone(datos["ia"])
        analisis = datos["analisis_ia"]
        self.assertEqual(analisis["estado"], "completo")
        secciones = {s["seccion"]: s for s in analisis["secciones"]}
        self.assertEqual(
            set(secciones),
            {"planes", "resumen", "argentina", "mundo", "que_vigilar", "costos", "propuesta", "vision"},
        )
        self.assertEqual(secciones["vision"]["estado"], "no_disponible")
        self.assertEqual(secciones["costos"]["estado"], "lista")
        self.assertEqual(list(secciones["argentina"]["fuentes"].keys()), [URL_REAL])  # la inventada no pasa
        self.assertEqual(secciones["propuesta"]["contenido"]["objeciones"], ["Mucha concentración."])
        self.assertNotIn("{{", json.dumps(analisis["secciones"]))
        self.assertNotIn("45,3%", json.dumps(analisis["secciones"], ensure_ascii=False))
        self.assertGreater(float(analisis["costo_usd"]), 0)
        # La variante aplica ajustes acotados por banda sin modificar la cartera de la corrida
        banda = cargar_config("perfil")["limites"]["banda_instrumento_pp"]
        var_filas = analisis["variante"]["filas"]
        qqq = next(f for f in var_filas if f["ticker"] == "QQQ")
        self.assertLessEqual(qqq["peso"], qqq["estrategico"] + banda + 1e-9)
        self.assertAlmostEqual(sum(f["peso"] for f in var_filas), 100)
        for pedido in cliente.pedidos:
            self.assertNotIn("temperature", pedido)
            self.assertNotIn("tool_choice", pedido)

    def test_si_la_ia_falla_queda_la_recomendacion_por_reglas(self):
        class Roto:
            beta = N(messages=N(stream=lambda **kw: (_ for _ in ()).throw(RuntimeError("sin conexión"))))

        datos = deps.correr_mensual(
            RepositorioSQLite(base_de_prueba.crear()),
            ia=True,
            actualizar_datos=False,
            log=lambda _: None,
            cliente=Roto(),
            guardar=True,
        )
        self.assertEqual(datos["estado"], "ok")
        self.assertTrue(datos["recomendacion"]["filas"])
        self.assertEqual(datos["analisis_ia"]["estado"], "fallido")
        self.assertEqual(cartera.LIQUIDEZ, datos["recomendacion"]["filas"][-1]["ticker"])

    def test_reintentar_seccion_parcial_crea_intento_nuevo_y_completa(self):
        from inversor.aplicacion import analisis_ia as usecase_ia

        class ClienteConPlanFallido(ClienteFalso):
            def __init__(self):
                super().__init__()
                self.fallar_explicar = True

            def responder(self, kw):
                if kw["tools"][-1]["name"] == "explicar" and self.fallar_explicar:
                    return mensaje([entrega("explicar", {"mal": []})])
                return super().responder(kw)

        repo = RepositorioSQLite(base_de_prueba.crear())
        cliente = ClienteConPlanFallido()
        datos = deps.correr_mensual(
            repo, ia=True, actualizar_datos=False, log=lambda _: None, cliente=cliente, guardar=True
        )
        analisis = datos["analisis_ia"]
        self.assertEqual(analisis["estado"], "parcial")
        sec_planes = next(s for s in analisis["secciones"] if s["seccion"] == "planes")
        self.assertEqual((sec_planes["estado"], sec_planes["intento"]), ("fallida", 1))

        cliente.fallar_explicar = False
        pasarela = deps.crear_pasarela_ia(cliente=cliente)
        actualizado = usecase_ia.reintentar_seccion(
            repo, datos["corrida"], analisis["version"], "planes", datos, cargar_config("perfil"), pasarela
        )
        self.assertEqual(actualizado["estado"], "completo")
        sec_planes2 = next(s for s in actualizado["secciones"] if s["seccion"] == "planes")
        self.assertEqual((sec_planes2["estado"], sec_planes2["intento"]), ("lista", 2))


if __name__ == "__main__":
    unittest.main()
