"""Corrida completa y servidor, con datos inventados y carpetas temporales."""

import http.client
import json
import re
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite, repositorios
from inversor.adaptadores.fuentes import calidad
from inversor.adaptadores.ia import proveedores
from inversor.adaptadores.secretos import boveda as secretos
from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.config.carga import config as cargar_config
from inversor.nucleo import rutas
from inversor.nucleo.fechas import hoy as hoy_actual

from tests import base_de_prueba
from tests.unidad.test_secretos import cifrador_falso


class Sistema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        raiz = Path(cls.carpeta.name)
        cls.parches = [
            mock.patch.object(rutas, "DATOS", raiz / "datos"),
            mock.patch.object(rutas, "INFORMES", raiz / "informes"),
        ]
        for p in cls.parches:
            p.start()
        base = base_de_prueba.crear(raiz / "datos" / "inversor.db")
        cls.informe = deps.correr_mensual(RepositorioSQLite(base), actualizar_datos=False, log=lambda _: None)
        base.close()
        cls.http = servidor.servir(puerto=0, abrir_navegador=False)
        cls.puerto = cls.http.server_address[1]
        con = http.client.HTTPConnection("127.0.0.1", cls.puerto, timeout=10)
        try:
            con.request(
                "POST",
                "/api/v1/sesion",
                json.dumps({"k": cls.http.secreto_arranque}).encode("utf-8"),
                {"Host": f"127.0.0.1:{cls.puerto}", "Content-Type": "application/json", "X-Inversor": "1"},
            )
            r = con.getresponse()
            r.read()
            assert r.status == 204
            cls.cookie = (r.getheader("Set-Cookie") or "").split(";", 1)[0]
        finally:
            con.close()

    @classmethod
    def tearDownClass(cls):
        cls.http.apagar()
        for p in cls.parches:
            p.stop()
        cls.carpeta.cleanup()

    def pedir(self, metodo, ruta, cuerpo=None, cabeceras=None, con_encabezados=False, usar_cookie=True):
        conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=30)
        hdrs = {"Host": f"127.0.0.1:{self.puerto}"}
        if usar_cookie:
            hdrs["Cookie"] = self.cookie
        if metodo != "GET":
            hdrs["Content-Type"] = "application/json"
            hdrs["X-Inversor"] = "1"
        if cabeceras:
            hdrs.update(cabeceras)
        conexion.request(metodo, ruta, json.dumps(cuerpo) if cuerpo is not None else None, hdrs)
        r = conexion.getresponse()
        datos = r.read()
        conexion.close()
        return (r.status, datos, r.headers) if con_encabezados else (r.status, datos)

    def test_salud_y_token_de_sesion(self):
        codigo, datos = self.pedir("GET", "/api/salud", usar_cookie=False)
        self.assertEqual((codigo, json.loads(datos)["app"]), (200, "inversor"))
        # S-01 / D-37: sin cookie /api/sesion responde 401; con cookie no entrega token
        self.assertEqual(self.pedir("GET", "/api/sesion", usar_cookie=False)[0], 401)
        codigo, datos, encabezados = self.pedir("GET", "/api/sesion", con_encabezados=True)
        self.assertEqual(codigo, 200)
        self.assertNotIn("token", json.loads(datos))
        self.assertIsNone(encabezados.get("Access-Control-Allow-Origin"))
        self.assertEqual(self.pedir("GET", "/api/sesion", cabeceras={"Host": "otro.example"})[0], 403)

    def test_sin_el_token_ningun_post_pasa(self):
        for ruta in ("/api/actualizar", "/api/simular", "/api/aprobar", "/api/loquesea"):
            for token in ("", "otro", "ñ"):
                with mock.patch.object(self.http.gestor, "lanzar") as lanzar:
                    codigo = self.pedir("POST", ruta, {}, {"X-Inversor": token})[0]
                self.assertEqual(codigo, 403, (ruta, token))
                lanzar.assert_not_called()
        with mock.patch.object(
            self.http.gestor, "lanzar", return_value={"trabajo_id": "t1", "analisis_trabajo_id": None}
        ) as lanzar:
            self.assertEqual(self.pedir("POST", "/api/actualizar", {})[0], 202)
        lanzar.assert_called_once()

    def test_eleccion_de_la_ia(self):
        with mock.patch.dict("os.environ", {"OPENAI_API_KEY": "sk-secreta-de-prueba"}):
            codigo, datos = self.pedir("GET", "/api/ia")
        self.assertEqual(codigo, 200)
        self.assertNotIn(b"sk-secreta", datos)
        opciones = {o["id"]: o for o in json.loads(datos)["opciones"]}
        self.assertEqual(sorted(opciones), ["claude", "gemini", "openai"])
        self.assertTrue(opciones["openai"]["listo"])
        with mock.patch.object(
            self.http.gestor, "lanzar", return_value={"trabajo_id": "t2", "analisis_trabajo_id": "t3"}
        ) as lanzar:
            self.assertEqual(self.pedir("POST", "/api/actualizar", {"ia": True, "proveedor": "gemini"})[0], 202)
            lanzar.assert_called_once_with("informe_mensual", {"descargar": True, "ia": "gemini"})
            for malo in ("otro", ["openai"], 3):
                self.assertEqual(self.pedir("POST", "/api/actualizar", {"ia": True, "proveedor": malo})[0], 400)
            lanzar.assert_called_once()

    def test_politica_de_contenido(self):
        for ruta in ("/", "/api/estado"):
            encabezados = self.pedir("GET", ruta, con_encabezados=True)[2]
            politica = encabezados["Content-Security-Policy"]
            self.assertIn("default-src 'none'", politica)
            self.assertIn("script-src 'self'", politica)
            self.assertNotIn("script-src 'self' 'unsafe-inline'", politica)
            self.assertEqual(encabezados["Cross-Origin-Resource-Policy"], "same-origin")

    def test_el_html_no_tiene_scripts_adentro(self):
        pagina = self.pedir("GET", "/")[1].decode("utf-8")
        self.assertEqual(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", pagina), [])
        for nombre in re.findall(r'<script src="([^"]+)"', pagina):
            self.assertEqual(self.pedir("GET", f"/{nombre}")[0], 200, nombre)

    def test_manifiesto_e_iconos_de_la_ventana(self):
        pagina = self.pedir("GET", "/")[1].decode("utf-8")
        enlaces = re.findall(r'<(?:link|img)[^>]*(?:href|src)="([^"]*(?:icono|iconos/|manifest)[^"]*)"', pagina)
        self.assertIn("manifest.webmanifest", enlaces)
        for nombre in enlaces:
            self.assertEqual(self.pedir("GET", f"/{nombre}")[0], 200, nombre)
        for ruta, tipo in (
            ("/manifest.webmanifest", "application/manifest+json"),
            ("/iconos/inversor-32.png", "image/png"),
            ("/iconos/inversor.ico", "image/x-icon"),
        ):
            self.assertTrue(self.pedir("GET", ruta, con_encabezados=True)[2]["Content-Type"].startswith(tipo), ruta)

    def test_latidos_y_despedida(self):
        self.assertEqual(self.pedir("POST", "/api/latido", {"ventana": "a1"})[0], 200)
        self.assertIn("a1", self.http.vigia.ventanas)
        self.assertEqual(self.pedir("POST", "/api/adios", {"ventana": "a1"})[0], 200)
        self.assertNotIn("a1", self.http.vigia.ventanas)
        self.assertEqual(self.pedir("POST", "/api/abrir", {})[0], 200)
        for pedido in ({}, {"ventana": ""}, {"ventana": "x" * 200}):
            self.assertEqual(self.pedir("POST", "/api/latido", pedido)[0], 400, pedido)
        self.assertEqual(self.pedir("POST", "/api/adios", {"ventana": "a1"}, {"X-Inversor": "no"})[0], 403)

    def test_los_errores_van_al_registro_aunque_no_haya_consola(self):
        from inversor.api.rutas import legado as rutas_legado

        with (
            mock.patch.object(rutas_legado, "simular_proyeccion", side_effect=RuntimeError("falla de prueba")),
            mock.patch.object(sys, "stderr", None),
            self.assertLogs("inversor", "ERROR") as registro,
        ):
            codigo = self.pedir("POST", "/api/simular", {})[0]
        self.assertEqual(codigo, 500)
        self.assertIn("falla de prueba", registro.output[0])

    def test_servir_devuelve_el_servidor_y_se_puede_apagar(self):
        propio = servidor.servir(puerto=0, abrir_navegador=False)
        self.assertTrue(propio.direccion.startswith("http://127.0.0.1:"))
        self.assertNotEqual(propio.token, self.http.token)  # uno distinto por arranque
        propio.apagar()
        self.assertFalse(propio.hilo.is_alive())
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", propio.server_address[1]), timeout=2)

    def test_dos_servidores_nunca_comparten_puerto(self):
        otro = servidor.servir(puerto=self.puerto, abrir_navegador=False)
        self.addCleanup(otro.apagar)
        self.assertNotEqual(otro.server_address[1], self.puerto)

    def test_el_informe_queda_completo_y_guardado(self):
        self.assertIn(self.informe["estado"], ("ok", "parcial"))
        self.assertTrue(self.informe["recomendacion"]["filas"])
        for extension in ("md", "html", "json"):
            self.assertTrue((rutas.INFORMES / f"{self.informe['archivos']}.{extension}").is_file())
        json.dumps(self.informe)

    def test_estado_simulacion_y_aprobacion(self):
        codigo, datos = self.pedir("GET", "/api/estado")
        self.assertEqual(codigo, 200)
        informe = json.loads(datos)["informe"]
        self.assertTrue(informe["historial"])
        codigo, datos = self.pedir(
            "POST", "/api/simular", {"aporte": 300, "anios": 3, "pesos": {"mercado_amplio": 100}}
        )
        self.assertEqual(codigo, 200, datos)
        self.assertEqual(len(json.loads(datos)["p50"]), 37)
        codigo, datos = self.pedir("POST", "/api/aprobar", {"corrida": informe["corrida"]})
        self.assertTrue(json.loads(datos)["aprobada"])

    def test_pedidos_invalidos(self):
        self.assertEqual(self.pedir("POST", "/api/simular", {"pesos": {}})[0], 400)
        self.assertEqual(self.pedir("GET", "/..%2f..%2fcodigo%2fconfig%2fperfil.json")[0], 404)
        self.assertEqual(self.pedir("GET", "/api/estado", cabeceras={"Host": "otro.example"})[0], 403)
        self.assertEqual(self.pedir("POST", "/api/actualizar", {}, {"Origin": "https://otro.example"})[0], 403)
        self.assertEqual(self.pedir("POST", "/api/actualizar", {}, {"Content-Type": "text/plain"})[0], 403)

    def test_sin_precios_de_bonos_no_hay_recomendacion(self):
        base = base_de_prueba.crear()
        repo = RepositorioSQLite(base)
        base.execute("DELETE FROM fotos WHERE nombre='arg_bonds'")
        informe = deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None, guardar=False)
        self.assertEqual(informe["estado"], "sin_recomendacion")
        self.assertEqual(informe["recomendacion"]["filas"], [])
        self.assertTrue(calidad.chequeos(repo, cargar_config("universo"), hoy_actual())[0])

    def informe_con_volumen(self, volumen_de):
        """Informe sin guardar con las cotizaciones de bonos cambiadas por `volumen_de(ticker, anterior)`."""
        base = base_de_prueba.crear()
        foto = repositorios.leer_foto(base, "arg_bonds")[0]
        repositorios.guardar_foto(base, "arg_bonds", {t: {**f, "v": volumen_de(t, f["v"])} for t, f in foto.items()})
        informe = deps.correr_mensual(
            RepositorioSQLite(base), actualizar_datos=False, log=lambda _: None, guardar=False
        )
        bonos = [f["ticker"] for f in informe["recomendacion"]["filas"] if f["clase"] == "bonos_usd"]
        return informe, bonos

    def test_sin_operaciones_en_todo_el_panel_los_bonos_siguen_y_se_avisa(self):
        informe, bonos = self.informe_con_volumen(lambda ticker, v: 0)
        self.assertEqual(len(bonos), 2)
        self.assertIn("liquidez de los bonos", informe["avisos"][0])
        self.assertEqual([b["volumen"] for b in informe["bonos"]], [None] * len(informe["bonos"]))

    def test_con_mercado_abierto_un_bono_sin_operaciones_se_descarta(self):
        _, antes = self.informe_con_volumen(lambda ticker, v: v)
        informe, despues = self.informe_con_volumen(lambda ticker, v: 0 if ticker == f"{antes[0]}D" else v)
        self.assertNotIn(antes[0], despues)
        self.assertFalse([a for a in informe["avisos"] if "liquidez de los bonos" in a])

    def test_nunca_se_pisan_corridas(self):
        base = base_de_prueba.crear()
        repositorios.guardar_corrida(
            base, {"fecha": "2026-01-05", "estado": "ok"}, [("SPY", "x", 1.0, 100, "USD", 1000)]
        )
        repositorios.guardar_corrida(
            base, {"fecha": "2026-01-20", "estado": "ok"}, [("QQQ", "x", 1.0, 100, "USD", 1000)]
        )
        self.assertEqual(base.execute("SELECT COUNT(*) FROM corridas").fetchone()[0], 2)
        self.assertEqual([f["ticker"] for f in repositorios.recomendaciones_por_mes(base)["2026-01"]], ["QQQ"])

    def test_endpoints_ia_exigen_token(self):
        for ruta in ("/api/ia/probar", "/api/ia/desbloquear", "/api/ia/recuperar", "/api/ia/borrar"):
            self.assertEqual(self.pedir("POST", ruta, {}, {"X-Inversor": ""})[0], 403, ruta)

    def test_flujo_completo_claves_ia_desbloqueo_y_recuperacion(self):
        with tempfile.TemporaryDirectory() as tmp:
            p, d = cifrador_falso()
            boveda = secretos.Boveda("ia", carpeta=Path(tmp), proteger=p, desproteger=d, iteraciones=1000)
            with mock.patch.object(secretos, "BOVEDA_IA", boveda), mock.patch.dict("os.environ", {}, clear=True):
                # 1. Validaciones de entrada antes de llamar a red
                with mock.patch.object(proveedores, "probar") as probar_red:
                    self.assertEqual(self.pedir("POST", "/api/ia/probar", {"proveedor": "openai"})[0], 400)
                    self.assertEqual(
                        self.pedir(
                            "POST",
                            "/api/ia/probar",
                            {
                                "proveedor": "openai",
                                "clave": "sk-prueba-abc",
                                "contrasena": "12",
                                "preguntas": ["P1?", "P2?"],
                                "respuestas": ["R1", "R2"],
                            },
                        )[0],
                        400,
                    )
                    probar_red.assert_not_called()
                self.assertFalse(boveda.existe())

                # 2. Fallo de conexión no guarda nada
                with mock.patch.object(proveedores, "probar", side_effect=proveedores.ErrorIA("Clave rechazada")):
                    codigo, cuerpo = self.pedir(
                        "POST",
                        "/api/ia/probar",
                        {
                            "proveedor": "openai",
                            "clave": "sk-mala-123",
                            "contrasena": "pin-seguro",
                            "preguntas": ["¿Mascota?", "¿Ciudad?"],
                            "respuestas": ["Fido", "Cordoba"],
                        },
                    )
                self.assertEqual(codigo, 400)
                self.assertFalse(json.loads(cuerpo)["ok"])
                self.assertFalse(boveda.existe())

                # 3. Conexión válida crea la bóveda y no filtra secretos
                with mock.patch.object(proveedores, "probar", return_value={"ok": True, "aviso": ""}):
                    codigo, cuerpo = self.pedir(
                        "POST",
                        "/api/ia/probar",
                        {
                            "proveedor": "openai",
                            "clave": "sk-real-9999",
                            "contrasena": "pin-seguro",
                            "preguntas": ["¿Mascota?", "¿Ciudad?"],
                            "respuestas": ["Fido", "Cordoba"],
                        },
                    )
                self.assertEqual(codigo, 200, cuerpo)
                res = json.loads(cuerpo)
                self.assertTrue(res["ok"])
                op_o = next(o for o in res["ia"]["opciones"] if o["id"] == "openai")
                self.assertTrue(op_o["listo"])
                self.assertEqual(op_o["origen"], "guardada")
                for ruta in ("/api/ia", "/api/estado"):
                    bruto = self.pedir("GET", ruta)[1]
                    for secreto in (b"sk-real-9999", b"pin-seguro", b"Fido", b"Cordoba"):
                        self.assertNotIn(secreto, bruto)

                # 4. Bloqueo, desbloqueo fallido y recuperación por 2 preguntas
                boveda.bloquear()
                est = json.loads(self.pedir("GET", "/api/ia")[1])
                self.assertTrue(est["boveda"]["existe"])
                self.assertFalse(est["boveda"]["desbloqueada"])
                self.assertEqual(self.pedir("POST", "/api/ia/desbloquear", {"contrasena": "mal"})[0], 401)
                cod_p, body_p = self.pedir("GET", "/api/ia/preguntas")
                self.assertEqual(cod_p, 200)
                self.assertEqual(json.loads(body_p)["preguntas"], ["¿Mascota?", "¿Ciudad?"])
                self.assertEqual(
                    self.pedir(
                        "POST",
                        "/api/ia/recuperar",
                        {
                            "respuestas": ["Fido", "Otra"],
                            "nueva_contrasena": "pin-nuevo",
                        },
                    )[0],
                    401,
                )
                cod_r, body_r = self.pedir(
                    "POST",
                    "/api/ia/recuperar",
                    {
                        "respuestas": ["  fido ", " CORDOBA "],
                        "nueva_contrasena": "pin-nuevo",
                    },
                )
                self.assertEqual(cod_r, 200, body_r)
                op_o2 = next(o for o in json.loads(body_r)["ia"]["opciones"] if o["id"] == "openai")
                self.assertTrue(op_o2["listo"])

                # 5. Borrar un proveedor y borrar todo (incluso si ia.bin está corrupto)
                cod_b1, body_b1 = self.pedir("POST", "/api/ia/borrar", {"proveedor": "openai"})
                self.assertEqual(cod_b1, 200, body_b1)
                op_o3 = next(o for o in json.loads(body_b1)["ia"]["opciones"] if o["id"] == "openai")
                self.assertFalse(op_o3["listo"])
                (Path(tmp) / "ia.bin").write_bytes(b"{corrupto")
                boveda.bloquear()
                self.assertEqual(self.pedir("GET", "/api/ia/preguntas")[0], 400)
                cod_b2, _ = self.pedir("POST", "/api/ia/borrar", {"todas": True})
                self.assertEqual(cod_b2, 200)
                self.assertFalse(boveda.existe())

    def test_correccion_e0_proyeccion_usa_aporte_del_mes(self):
        base = base_de_prueba.crear()
        try:
            mes = hoy_actual().isoformat()[:7]
            repositorios.guardar_aporte(base, mes, 1_200_000)
            datos = deps.correr_mensual(
                RepositorioSQLite(base), actualizar_datos=False, log=lambda _: None, guardar=False
            )
            esperado = 1_200_000 / datos["ccl"]
            self.assertAlmostEqual(datos["proyeccion"]["aporte_usd"], esperado, places=6)
        finally:
            base.close()


if __name__ == "__main__":
    unittest.main()
