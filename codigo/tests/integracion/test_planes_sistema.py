"""Planes de punta a punta: base, servidor, línea de comandos, informe e IA simulada. Sin red."""

import contextlib
import http.client
import io
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from inversor import __main__ as linea
from inversor.adaptadores.base import RepositorioSQLite, migraciones, repositorios
from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.aplicacion import planes as gestion_planes
from inversor.dominio.informe import textos as informe
from inversor.nucleo import rutas
from inversor.nucleo.fechas import hoy as hoy_actual

from tests import base_de_prueba
from tests.unidad.test_agentes import ClienteFalso, entrega, mensaje


class Seguimiento(unittest.TestCase):
    def test_la_corrida_mensual_cierra_lo_vencido_y_avisa_lo_que_hay_que_revisar(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as carpeta:
            raiz = Path(carpeta)
            with (
                mock.patch.object(rutas, "DATOS", raiz / "datos"),
                mock.patch.object(rutas, "INFORMES", raiz / "informes"),
            ):
                base = base_de_prueba.crear(raiz / "datos" / "inversor.db")
                repo = RepositorioSQLite(base)
                dolares = [("DOLARES", "dolares", 1.0, 1.0, "USD", 1200.0)]
                for dias, elegido in ((120, False), (5, True)):
                    fecha = (hoy_actual() - timedelta(days=dias)).isoformat()
                    repositorios.guardar_plan(
                        base,
                        None,
                        {
                            "plan": "moderado",
                            "horizonte": 3,
                            "monto": 1000,
                            "fecha": fecha,
                            "huella": fecha,
                            "version_motor": "1.0",
                            "estado": "ok",
                            "elegido": elegido,
                            "metricas": {"esperado": 0.0, "p10": -0.01, "p90": 0.01, "var": 0.02},
                            "disparadores": [{"tipo": "ccl", "valor": 1, "texto": "El CCL supera $1."}],
                        },
                        "sistema",
                        dolares,
                    )
                resultado = deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None)
                self.assertEqual(len(repositorios.resultados_de_planes(base)), 1)
                self.assertEqual(len(resultado["planes"]["revisar"]), 1)
                self.assertIn("El CCL supera $1.", informe.markdown(resultado))
                guardados = gestion_planes.guardados(repo)
                self.assertEqual(guardados["acierto"]["total"]["cerrados"], 1)
                self.assertEqual(guardados["avisos"], resultado["planes"]["revisar"])
                repo.cerrar()


class ConServidor(unittest.TestCase):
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
        con = http.client.HTTPConnection("127.0.0.1", cls.puerto, timeout=15)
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

    def pedir(self, metodo, ruta, cuerpo=None, cabeceras=None, con_token=True):
        conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=60)
        cabeceras = {"Host": f"127.0.0.1:{self.puerto}", "Cookie": self.cookie, **(cabeceras or {})}
        if metodo in ("POST", "PUT", "DELETE"):
            cabeceras["Content-Type"] = "application/json"
            if con_token:
                cabeceras["X-Inversor"] = "1"
        conexion.request(metodo, ruta, json.dumps(cuerpo) if cuerpo is not None else None, cabeceras)
        r = conexion.getresponse()
        datos = r.read()
        conexion.close()
        return r.status, (json.loads(datos) if datos else None), r.headers

    def paquete(self):
        return self.pedir("GET", "/api/v1/planes/paquete")[1]

    def contar_planes(self):
        return len(self.pedir("GET", "/api/v1/planes")[1]["planes"])

    def test_la_corrida_mensual_guarda_el_paquete_y_los_cuatro_planes(self):
        self.assertEqual(len(self.informe["planes"]["planes"]), 4)
        guardados = self.pedir("GET", "/api/v1/planes")[1]["planes"]
        self.assertGreaterEqual(len([p for p in guardados if p["origen"] == "sistema"]), 4)
        uno = self.pedir("GET", f"/api/v1/planes/{guardados[-1]['id']}")[1]
        self.assertIn("metricas", uno)
        self.assertEqual(self.pedir("GET", "/api/v1/planes/999999")[0], 404)

    def test_el_paquete_se_sirve_con_su_huella_como_etiqueta(self):
        codigo, paquete, cabeceras = self.pedir("GET", "/api/v1/planes/paquete")
        self.assertEqual(codigo, 200)
        self.assertEqual(cabeceras["ETag"], f'"{paquete["huella"]}"')
        codigo, cuerpo, _ = self.pedir("GET", "/api/v1/planes/paquete", cabeceras={"If-None-Match": cabeceras["ETag"]})
        self.assertEqual((codigo, cuerpo), (304, None))
        self.assertEqual(self.pedir("GET", "/api/v1/planes/paquete?corrida=999")[0], 404)
        self.assertEqual(self.pedir("GET", "/api/v1/planes/paquete?corrida=x")[0], 422)

    def test_sin_token_no_se_guarda_nada(self):
        antes = self.contar_planes()
        for metodo, ruta in (
            ("POST", "/api/v1/planes"),
            ("POST", "/api/v1/planes/calculo"),
            ("PUT", f"/api/v1/aportes/{hoy_actual().isoformat()[:7]}"),
        ):
            self.assertEqual(self.pedir(metodo, ruta, {"monto": "1"}, con_token=False)[0], 403)
        self.assertEqual(self.contar_planes(), antes)

    def test_guardar_recalcula_en_el_servidor_y_no_confia_en_el_navegador(self):
        codigo, plan, _ = self.pedir(
            "POST",
            "/api/v1/planes",
            {
                "plan": "alto",
                "horizonte": 6,
                "monto": "1000000",
                "confirmacion": "CONFIRMAR",
            },
        )
        self.assertEqual(codigo, 201, plan)
        self.assertLess(plan["metricas"]["esperado"], 1)
        guardado = self.pedir("GET", f"/api/v1/planes/{plan['id']}")[1]
        # Lo que la persona elige seguir se guarda como suyo ("usuario"); los del sistema calibran el motor.
        self.assertEqual((guardado["origen"], guardado["monto"]), ("usuario", 1_000_000))

    def test_seguir_otro_plan_del_mismo_plazo_reemplaza_al_anterior_sin_borrar_nada(self):
        pedido = {"horizonte": 6, "monto": "1000000", "confirmacion": "CONFIRMAR"}
        antes = self.contar_planes()
        primero = self.pedir("POST", "/api/v1/planes", {**pedido, "plan": "moderado"})[1]["id"]
        segundo = self.pedir("POST", "/api/v1/planes", {**pedido, "plan": "alto"})[1]["id"]
        tarjetas = self.pedir("GET", "/api/v1/mi-plan")[1]["tarjetas"]
        a_6_meses = [t for t in tarjetas if t["horizonte"] == 6]
        self.assertEqual([t["plan_id"] for t in a_6_meses], [segundo])
        self.assertEqual(a_6_meses[0]["perfil"], "alto")
        self.assertEqual(self.contar_planes(), antes + 2)  # nada se borró
        self.assertIsNotNone(self.pedir("GET", f"/api/v1/planes/{primero}")[1])

    def test_un_ajuste_que_viola_un_limite_da_422_y_no_se_guarda(self):
        antes = self.contar_planes()
        codigo, cuerpo, _ = self.pedir(
            "POST",
            "/api/v1/planes",
            {
                "plan": "moderado",
                "horizonte": 3,
                "monto": "1000000",
                "manual": {"cripto": 1.0},
                "confirmacion": "CONFIRMAR",
            },
        )
        self.assertEqual(codigo, 422)
        self.assertIn("cripto", json.dumps(cuerpo).lower())
        self.assertEqual(self.contar_planes(), antes)

    def test_un_ajuste_valido_queda_como_ajuste(self):
        codigo, plan, _ = self.pedir(
            "POST",
            "/api/v1/planes",
            {
                "plan": "alto",
                "horizonte": 3,
                "monto": "500000",
                "manual": {"dolares": 0.95, "liquidez": 0.05},
                "confirmacion": "CONFIRMAR",
            },
        )
        self.assertEqual(codigo, 201, plan)
        self.assertEqual(self.pedir("GET", f"/api/v1/planes/{plan['id']}")[1]["origen"], "ajuste")

    def test_pedidos_mal_formados_dan_422(self):
        paquete = self.paquete()
        arriba = paquete["topes"]["alto"]["3"]["maximo"] + 0.05
        for cuerpo in (
            {"plan": "otro", "horizonte": 3, "monto": "1000000"},
            {"plan": "alto", "horizonte": 4, "monto": "1000000"},
            {"plan": "alto", "horizonte": 3, "monto": "0"},
            {"plan": "alto", "horizonte": 3, "monto": "100000000000"},
            {"plan": "alto", "horizonte": 3, "monto": "1000000", "manual": [1]},
            [1, 2],
        ):
            self.assertEqual(self.pedir("POST", "/api/v1/planes", cuerpo)[0], 422, cuerpo)
        self.assertEqual(
            self.pedir("POST", "/api/v1/planes", {"plan": "alto", "horizonte": 3, "monto": "1000000", "tope": arriba})[
                0
            ],
            409,
        )

    def test_el_aporte_del_mes_se_guarda_y_se_ve_en_el_estado(self):
        mes = hoy_actual().isoformat()[:7]
        codigo, datos, _ = self.pedir("PUT", f"/api/v1/aportes/{mes}", {"monto": "750000"})
        self.assertEqual((codigo, float(datos["monto"]), datos["propio"]), (200, 750000.0, True))
        ultimo = self.pedir("GET", "/api/v1/informes/ultimo")[1]
        self.assertIn("recomendacion", ultimo)
        for cuerpo in ({"monto": "-1"}, {"monto": "abc"}):
            self.assertEqual(self.pedir("PUT", f"/api/v1/aportes/{mes}", cuerpo)[0], 422, cuerpo)

    def test_el_informe_trae_los_planes_y_el_texto_fijo(self):
        texto = informe.markdown(self.informe)
        self.assertIn("## Planes a 3 y 6 meses", texto)
        self.assertIn("No es asesoramiento financiero. Los rangos son escenarios, no promesas.", texto)


class SinRed(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        for nombre, destino in (("DATOS", self.raiz / "datos"), ("INFORMES", self.raiz / "informes")):
            p = mock.patch.object(rutas, nombre, destino)
            p.start()
            self.addCleanup(p.stop)

    def base(self):
        base = base_de_prueba.crear(self.raiz / "datos" / "inversor.db")
        self.addCleanup(base.close)
        return base

    def test_migrar_desde_la_version_2_no_pierde_nada(self):
        from inversor.adaptadores.base import conexion

        ruta = self.raiz / "datos" / "inversor.db"
        with mock.patch.object(conexion, "MIGRACIONES", migraciones.MIGRACIONES[:2]):
            vieja = base_de_prueba.crear(ruta)
            repositorios.guardar_aporte(vieja, "2026-11", 123)
            vieja.close()
        nueva = conexion.abrir(ruta)
        self.addCleanup(nueva.close)
        self.assertEqual(migraciones.version(nueva), migraciones.MIGRACIONES[-1][0])
        self.assertEqual(repositorios.aporte_del_mes(nueva, "2026-11"), 123)
        self.assertEqual(repositorios.listar_planes(nueva), [])
        self.assertTrue(repositorios.leer_serie(nueva, "px:SPY"))

    def test_si_los_planes_fallan_el_informe_sale_igual(self):
        with mock.patch.object(gestion_planes, "preparar", side_effect=RuntimeError("boom")):
            datos = deps.correr_mensual(RepositorioSQLite(self.base()), actualizar_datos=False, log=lambda _: None)
        self.assertTrue(datos["recomendacion"]["filas"])
        self.assertIsNone(datos["planes"])
        self.assertTrue(any("boom" in a for a in datos["avisos"]))

    def test_repetir_la_corrida_no_duplica_los_planes_del_sistema(self):
        base = self.base()
        repo = RepositorioSQLite(base)
        deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None)
        deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None)
        self.assertEqual(len(repositorios.listar_planes(base)), 4)

    def test_el_aporte_cargado_cambia_las_compras(self):
        base = self.base()
        repositorios.guardar_aporte(base, hoy_actual().isoformat()[:7], 2_000_000)
        datos = deps.correr_mensual(RepositorioSQLite(base), actualizar_datos=False, log=lambda _: None, guardar=False)
        self.assertEqual(datos["recomendacion"]["aporte"], 2_000_000)

    def test_una_validacion_con_otros_parametros_no_se_usa(self):
        base = self.base()
        repositorios.guardar_validacion(
            base,
            {
                "fecha": hoy_actual().isoformat(),
                "version_motor": "x",
                "parametros": "otros",
                "estado": "aprobado",
                "resultados": [{"perfil": "alto", "horizonte": 3}],
            },
        )
        resultado = gestion_planes.preparar(RepositorioSQLite(base))
        self.assertEqual(resultado["validacion"]["estado"], "sin_validar")

    def test_la_linea_de_comandos_muestra_un_plan(self):
        self.base().close()
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            linea.main(["plan", "--riesgo", "alto", "--meses", "3", "--monto", "900000", "--sin-bajar"])
        self.assertIn("Plan alto a 3 meses", salida.getvalue())
        self.assertIn("$900.000", salida.getvalue())

    def test_la_ia_explica_sin_recibir_el_monto(self):
        class ConPlanes(ClienteFalso):
            def responder(self, kw):
                if kw["tools"][-1]["name"] == "explicar":
                    return mensaje(
                        [
                            entrega(
                                "explicar",
                                {
                                    "parrafos": [
                                        "El plan alto arriesga {{plan.alto.3.cvar}} en el peor caso. Ganará 40% seguro."
                                    ]
                                },
                            )
                        ]
                    )
                return super().responder(kw)

        base = self.base()
        repositorios.guardar_aporte(base, hoy_actual().isoformat()[:7], 7_654_321)
        cliente = ConPlanes()
        datos = deps.correr_mensual(
            RepositorioSQLite(base),
            ia=True,
            actualizar_datos=False,
            log=lambda _: None,
            cliente=cliente,
            guardar=True,
        )
        sec_planes = next(s for s in datos["analisis_ia"]["secciones"] if s["seccion"] == "planes")
        explicacion = " ".join(sec_planes["contenido"]["parrafos"])
        self.assertIn("El plan alto arriesga", explicacion)
        self.assertNotIn("40%", explicacion)
        pedido = next(p for p in cliente.pedidos if p["tools"][-1]["name"] == "explicar")
        enviado = json.dumps(pedido["messages"], ensure_ascii=False)
        for rastro in ("7654321", "7.654.321"):
            self.assertNotIn(rastro, enviado)


if __name__ == "__main__":
    unittest.main()
