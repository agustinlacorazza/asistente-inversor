"""Cierre de planes vencidos, acierto acumulado y disparadores, con reloj falso y precios elegidos a mano."""

import unittest
from datetime import date, timedelta
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite, conexion, repositorios
from inversor.aplicacion import planes as app_planes
from inversor.config.carga import config
from inversor.dominio.planes.seguimiento import acierto_desde_resultados
from inversor.dominio.renta_fija import flujos as rf_flujos

BONOS_CFG = config("bonos")

DESDE = date(2026, 1, 5)
FIN = date(2026, 4, 5)  # tres meses después


def diaria(desde, hasta, valor):
    """[(fecha, valor(fecha))] de todos los días del tramo."""
    dias = (hasta - desde).days
    return [(desde + timedelta(days=i), valor(desde + timedelta(days=i))) for i in range(dias + 1)]


def escalon(antes, despues, cambio=date(2026, 2, 1)):
    return lambda d: antes if d < cambio else despues


def mercado(hasta=date(2026, 5, 29), ccl=(1000, 1100), spy=(500, 550), gd30=(60, 63), riesgo=(700, 650)):
    base = conexion.abrir(":memory:")
    for nombre, (antes, despues) in {"dolar:ccl": ccl, "px:SPY": spy, "bono:GD30": gd30, "riesgo_pais": riesgo}.items():
        repositorios.guardar_serie(base, nombre, diaria(date(2025, 12, 1), hasta, escalon(antes, despues)), "prueba")
    repositorios.guardar_serie(base, "bcra:badlar", diaria(date(2025, 12, 1), hasta, lambda d: 36.5), "prueba")
    return base


POSICIONES = [
    ("SPY", "mercado_amplio", 0.4, 500.0, "USD", 1000.0),
    ("GD30", "bonos_usd", 0.2, 60.0, "USD", 1000.0),
    ("S1", "pesos", 0.1, 105.0, "ARS", 1000.0),
    ("LIQUIDEZ", "liquidez", 0.1, 1.0, "ARS", 1000.0),
    ("DOLARES", "dolares", 0.2, 1.0, "USD", 1000.0),
]


def guardar(base, fecha=DESDE, perfil="moderado", horizonte=3, origen="sistema", posiciones=POSICIONES, **extra):
    plan = {
        "plan": perfil,
        "horizonte": horizonte,
        "monto": 1_000_000,
        "fecha": fecha.isoformat(),
        "huella": f"{perfil}{horizonte}{fecha}{origen}",
        "version_motor": "1.0",
        "estado": "ok",
        "tope": {"cvar": 0.1},
        "costo_estimado": 5_000,
        "r_pesos": {"S1": 0.08},
        "metricas": {"esperado": 0.01, "p10": -0.03, "p90": 0.05, "var": 0.04, "cvar": 0.06},
        "disparadores": [],
        **extra,
    }
    return repositorios.guardar_plan(base, None, plan, origen, posiciones)


def el(dia):
    return mock.patch.object(app_planes, "hoy_actual", lambda: dia)


class Cierre(unittest.TestCase):
    def test_resultado_calculado_a_mano(self):
        base = mercado()
        repo = RepositorioSQLite(base)
        plan_id = guardar(base)
        with el(date(2026, 4, 10)):
            self.assertEqual(app_planes.cerrar_vencidos(repo), 1)
        cobrado = sum(
            f["interes"] + f["capital"] for f in rf_flujos.flujos("GD30", BONOS_CFG) if DESDE < f["fecha"] <= FIN
        )
        self.assertGreater(cobrado, 0, "en el tramo hay un cupón de GD30")
        dolar = 1000 / 1100
        caucion = (1 + 0.365 / 365) ** (FIN - DESDE).days
        esperado = (
            0.4 * (550 / 500 - 1)
            + 0.2 * ((63 + cobrado) / 60 - 1)
            + 0.1 * (1.08 * dolar - 1)
            + 0.1 * (caucion * dolar - 1)
            + 0.2 * 0
            - 5_000 / 1_000_000
        )
        r = repositorios.resultados_de_planes(base)[0]
        self.assertAlmostEqual(r["resultado_usd"], esperado, places=9)
        self.assertEqual(r["fecha_cierre"], FIN.isoformat())
        self.assertEqual(r["dentro_del_rango"], int(-0.03 <= esperado <= 0.05))
        self.assertEqual(r["supero_var"], int(-esperado > 0.04))
        resumen = repositorios.listar_planes(base)[0]
        self.assertEqual((resumen["id"], resumen["cerrado"]), (plan_id, FIN.isoformat()))

    def test_se_cierra_una_sola_vez(self):
        base = mercado()
        repo = RepositorioSQLite(base)
        guardar(base)
        with el(date(2026, 4, 10)):
            app_planes.cerrar_vencidos(repo)
            primero = repositorios.resultados_de_planes(base)
            repositorios.guardar_serie(base, "px:SPY", [(FIN, 900.0)], "prueba")
            self.assertEqual(app_planes.cerrar_vencidos(repo), 0)
        self.assertEqual(repositorios.resultados_de_planes(base), primero)

    def test_no_se_cierra_antes_de_tiempo(self):
        base = mercado()
        repo = RepositorioSQLite(base)
        guardar(base)
        for dia in (FIN - timedelta(days=1), FIN):  # el mismo día todavía no hay precio de cierre
            with el(dia):
                self.assertEqual(app_planes.cerrar_vencidos(repo), 0)

    def test_no_se_cierra_con_datos_viejos(self):
        base = mercado(hasta=date(2026, 3, 20))
        guardar(base)
        with el(date(2026, 4, 10)):
            self.assertEqual(app_planes.cerrar_vencidos(RepositorioSQLite(base)), 0)

    def test_sin_un_precio_queda_abierto(self):
        base = mercado()
        guardar(base, posiciones=[("NOEXISTE", "mercado_amplio", 1.0, 10.0, "USD", 1000.0)])
        with el(date(2026, 4, 10)):
            self.assertEqual(app_planes.cerrar_vencidos(RepositorioSQLite(base)), 0)
        self.assertEqual(repositorios.resultados_de_planes(base), [])


class Acierto(unittest.TestCase):
    def test_cuenta_un_plan_del_sistema_por_mes(self):
        base = mercado()
        solo_dolares = [("DOLARES", "dolares", 1.0, 1.0, "USD", 1000.0)]
        guardar(base, posiciones=solo_dolares)  # resultado -0,5%: dentro del rango
        guardar(base, fecha=DESDE + timedelta(days=2), posiciones=solo_dolares)  # mismo mes: no suma
        guardar(base, origen="ajuste", posiciones=solo_dolares)  # ajuste del usuario: no suma
        guardar(base, perfil="alto", posiciones=[("SPY", "mercado_amplio", 1.0, 500.0, "USD", 1000.0)])
        with el(date(2026, 4, 10)):
            app_planes.cerrar_vencidos(RepositorioSQLite(base))
        a = acierto_desde_resultados(repositorios.resultados_de_planes(base))
        self.assertEqual(a["total"], {"cerrados": 2, "dentro_del_rango": 1, "supero_var": 0})
        self.assertEqual(
            [(f["plan"], f["horizonte"], f["cerrados"]) for f in a["filas"]], [("alto", 3, 1), ("moderado", 3, 1)]
        )


class Disparadores(unittest.TestCase):
    def activos(self, base, dia=date(2026, 2, 10)):
        with el(dia):
            return {(d["plan_id"], d["tipo"]) for d in app_planes.disparadores_planes(RepositorioSQLite(base))}

    def con_niveles(self, base, **extra):
        return guardar(
            base,
            disparadores=[
                {"tipo": "ccl", "valor": 1050, "texto": "El CCL supera $1.050."},
                {"tipo": "riesgo_pais", "valor": 900, "texto": "El riesgo país supera 900 puntos."},
                {"tipo": "caida", "valor": 0.04, "texto": "El plan acumula una pérdida mayor al 4,0%."},
                {"tipo": "vencimiento", "valor": "2026-03-01", "ticker": "S1", "texto": "Venció S1."},
            ],
            **extra,
        )

    def test_aparecen_y_desaparecen_con_los_datos(self):
        base = mercado(ccl=(1000, 1100), riesgo=(700, 950), spy=(500, 350))
        plan_id = self.con_niveles(base)
        self.assertEqual(self.activos(base, date(2026, 1, 20)), set())  # antes del salto
        self.assertEqual(self.activos(base), {(plan_id, "ccl"), (plan_id, "riesgo_pais"), (plan_id, "caida")})
        self.assertIn((plan_id, "vencimiento"), self.activos(base, date(2026, 3, 2)))

    def test_un_plan_cerrado_no_avisa(self):
        base = mercado(riesgo=(700, 950))
        self.con_niveles(base)
        with el(date(2026, 4, 10)):
            app_planes.cerrar_vencidos(RepositorioSQLite(base))
        self.assertEqual(self.activos(base, date(2026, 4, 10)), set())

    def test_regla_que_dejo_de_aprobar(self):
        base = mercado()
        reglas = {"3": {"tendencia": {"aprobada": True}}}
        plan_id = guardar(base, validacion={"estado": "aprobado", "reglas": reglas})
        self.assertEqual(self.activos(base), set())
        repositorios.guardar_validacion(
            base,
            {
                "fecha": "2026-02-01",
                "version_motor": "1.0",
                "resultados": [{"horizonte": 3, "perfil": "moderado"}],
                "reglas": {"3": {"tendencia": {"aprobada": False}}},
            },
        )
        self.assertEqual(self.activos(base), {(plan_id, "regla")})

    def test_los_avisos_son_solo_de_los_planes_que_el_usuario_guardo(self):
        base = mercado(ccl=(1000, 1100))
        self.con_niveles(base)  # del sistema, guardado solo
        self.con_niveles(base, fecha=DESDE + timedelta(days=1), elegido=True)
        with el(date(2026, 2, 10)):
            avisos = app_planes.avisos_planes(RepositorioSQLite(base))
        self.assertEqual(len(avisos), 1)
        self.assertIn("06/01/2026", avisos[0])
        self.assertIn("El CCL supera $1.050.", avisos[0])


if __name__ == "__main__":
    unittest.main()
