"""G6: un plan seguido por plazo y su seguimiento mes a mes contra la inflación del INDEC."""

import sqlite3
import unittest
from datetime import date

from inversor.adaptadores.base import RepositorioSQLite, repositorios
from inversor.aplicacion import planes as app_planes
from inversor.aplicacion import seguimiento_mensual as seguimiento
from inversor.dominio.planes.seguimiento_mensual import meses_del_plan

from tests.integracion.test_seguimiento_planes import DESDE, FIN, el, guardar, mercado

HOY = date(2026, 4, 10)
INDEC = {"2026-01": 2.0, "2026-02": 3.0, "2026-03": 2.5}


def con_inflacion(base, valores):
    """Cada mes publicado por el INDEC, con la fecha del último día del mes al que se refiere."""
    ultimos = {"2026-01": date(2026, 1, 31), "2026-02": date(2026, 2, 28), "2026-03": date(2026, 3, 31)}
    repositorios.guardar_serie(base, "bcra:inflacion_mensual", [(ultimos[m], v) for m, v in valores.items()], "prueba")


def preparar(valores=None):
    base = mercado()
    con_inflacion(base, INDEC if valores is None else valores)
    return base, RepositorioSQLite(base)


class Meses(unittest.TestCase):
    def test_el_primer_mes_es_parcial_y_el_ultimo_termina_con_el_plan(self):
        meses = meses_del_plan(DESDE, FIN, HOY)
        self.assertEqual([m[0] for m in meses], ["2026-01", "2026-02", "2026-03", "2026-04"])
        clave, inicio, fin, fraccion = meses[0]
        self.assertEqual((inicio, fin), (DESDE, date(2026, 1, 31)))
        self.assertAlmostEqual(fraccion, 26 / 31)
        self.assertEqual(meses[-1][2], FIN)
        self.assertAlmostEqual(meses[-1][3], 5 / 30)

    def test_no_se_miden_meses_que_todavia_no_terminaron(self):
        meses = meses_del_plan(DESDE, FIN, date(2026, 3, 15))
        self.assertEqual([m[0] for m in meses], ["2026-01", "2026-02"])


class SeguimientoMensual(unittest.TestCase):
    def test_cada_mes_se_mide_contra_la_inflacion_publicada(self):
        base, repo = preparar()
        plan_id = guardar(base, origen="usuario")
        with el(HOY):
            seguimiento.actualizar(repo, hoy=HOY)
        filas = repo.leer_seguimiento_mensual(plan_id)
        self.assertEqual([f["mes"] for f in filas], ["2026-01", "2026-02", "2026-03", "2026-04"])
        febrero = filas[1]
        self.assertAlmostEqual(febrero["inflacion"], 0.03)
        self.assertEqual(febrero["fuente_inflacion"], "indec")
        enero = filas[0]
        self.assertAlmostEqual(enero["inflacion"], 1.02 ** (26 / 31) - 1)
        for f in filas:
            self.assertAlmostEqual(f["real"], (1 + f["r_pesos"]) / (1 + f["inflacion"]) - 1, places=12)
        # En febrero el dólar sube 10 %: lo que está en dólares le gana a la inflación del mes.
        self.assertGreater(febrero["real"], 0.03)

    def test_los_meses_juntos_dan_lo_que_rindio_el_plan_en_pesos(self):
        base, repo = preparar()
        plan_id = guardar(base, origen="usuario")
        with el(HOY):
            seguimiento.actualizar(repo, hoy=HOY)
        filas = repo.leer_seguimiento_mensual(plan_id)
        junto = 1.0
        for f in filas[:3]:
            junto *= 1 + f["r_pesos"]
        plan = repo.leer_plan(plan_id)
        m = app_planes._mercado_seguimiento(repo)
        posiciones = repo.posiciones_de_plan(plan_id)
        en_dolares = m.resultado(plan, posiciones, DESDE, date(2026, 3, 31), FIN)
        a_mano = (1 + en_dolares) * 1100 / 1000
        self.assertAlmostEqual(junto, a_mano, places=9)

    def test_un_mes_sin_dato_del_indec_va_marcado_como_estimado_y_se_corrige_sin_pisar(self):
        base, repo = preparar({"2026-01": 2.0, "2026-02": 3.0})
        plan_id = guardar(base, origen="usuario")
        with el(HOY):
            seguimiento.actualizar(repo, hoy=HOY)
        marzo = [f for f in repo.leer_seguimiento_mensual(plan_id) if f["mes"] == "2026-03"][0]
        self.assertEqual(marzo["fuente_inflacion"], "estimada")
        con_inflacion(base, INDEC)
        with el(HOY):
            seguimiento.actualizar(repo, hoy=HOY)
        marzo = [f for f in repo.leer_seguimiento_mensual(plan_id) if f["mes"] == "2026-03"][0]
        self.assertAlmostEqual(marzo["inflacion"], 0.025)
        self.assertEqual(marzo["fuente_inflacion"], "indec")
        filas_marzo = base.execute(
            "SELECT fuente_inflacion FROM seguimiento_mensual WHERE plan_id=? AND mes='2026-03' ORDER BY id", (plan_id,)
        ).fetchall()
        self.assertEqual([f[0] for f in filas_marzo], ["estimada", "indec"])

    def test_repetirlo_no_duplica_filas(self):
        base, repo = preparar()
        plan_id = guardar(base, origen="usuario")
        with el(HOY):
            seguimiento.actualizar(repo, hoy=HOY)
            seguimiento.actualizar(repo, hoy=HOY)
        self.assertEqual(base.execute("SELECT COUNT(*) FROM seguimiento_mensual").fetchone()[0], 4)
        self.assertEqual(len(repo.leer_seguimiento_mensual(plan_id)), 4)

    def test_lo_guardado_no_se_puede_modificar_ni_borrar(self):
        base, repo = preparar()
        guardar(base, origen="usuario")
        with el(HOY):
            seguimiento.actualizar(repo, hoy=HOY)
        with self.assertRaises(sqlite3.DatabaseError):
            base.execute("UPDATE seguimiento_mensual SET real = 9")
        with self.assertRaises(sqlite3.DatabaseError):
            base.execute("DELETE FROM seguimiento_mensual")

    def test_los_planes_del_sistema_no_se_siguen_mes_a_mes(self):
        base, repo = preparar()
        guardar(base, origen="sistema")
        with el(HOY):
            seguimiento.actualizar(repo, hoy=HOY)
        self.assertEqual(base.execute("SELECT COUNT(*) FROM seguimiento_mensual").fetchone()[0], 0)


class UnPlanPorPlazo(unittest.TestCase):
    def test_aprobar_otro_del_mismo_plazo_cierra_el_anterior_y_no_borra_nada(self):
        base, repo = preparar()
        primero = guardar(base, origen="usuario", horizonte=3)
        otro_plazo = guardar(base, origen="usuario", horizonte=6, perfil="alto")
        segundo = guardar(base, fecha=date(2026, 2, 3), origen="usuario", horizonte=3, perfil="alto")
        repo.reemplazar_anteriores(segundo)
        seguidos = {p["id"] for p in repo.planes_seguidos()}
        self.assertEqual(seguidos, {segundo, otro_plazo})
        self.assertNotIn(primero, seguidos)
        self.assertEqual(base.execute("SELECT COUNT(*) FROM planes").fetchone()[0], 3)
        self.assertEqual(
            base.execute("SELECT reemplazado_por FROM planes_reemplazados WHERE plan_id=?", (primero,)).fetchone()[0],
            segundo,
        )

    def test_reemplazar_no_toca_los_planes_del_sistema(self):
        base, repo = preparar()
        del_sistema = guardar(base, origen="sistema", horizonte=3)
        mio = guardar(base, origen="usuario", horizonte=3)
        repo.reemplazar_anteriores(mio)
        self.assertEqual(base.execute("SELECT COUNT(*) FROM planes_reemplazados").fetchone()[0], 0)
        self.assertEqual([p["id"] for p in repo.planes_seguidos()], [mio])
        self.assertNotEqual(del_sistema, mio)

    def test_lo_reemplazado_no_se_puede_modificar_ni_borrar(self):
        base, repo = preparar()
        primero = guardar(base, origen="usuario")
        segundo = guardar(base, origen="usuario", perfil="alto")
        repo.reemplazar_anteriores(segundo)
        with self.assertRaises(sqlite3.DatabaseError):
            base.execute("DELETE FROM planes_reemplazados WHERE plan_id=?", (primero,))


class MiPlan(unittest.TestCase):
    def test_la_tarjeta_junta_lo_que_pasa_contra_la_inflacion_y_contra_lo_previsto(self):
        base, repo = preparar()
        plan_id = guardar(base, origen="usuario", horizonte=3, real={"esperado": 0.01, "p10": -0.04, "p90": 0.06})
        with el(date(2026, 3, 20)):
            seguimiento.actualizar(repo, hoy=date(2026, 3, 20))
            tarjetas = seguimiento.mi_plan(repo, hoy=date(2026, 3, 20))
        self.assertEqual(len(tarjetas), 1)
        t = tarjetas[0]
        self.assertEqual((t["plan_id"], t["horizonte"], t["estado"]), (plan_id, 3, "en_curso"))
        self.assertEqual([m["mes"] for m in t["meses"]], ["2026-01", "2026-02"])
        self.assertEqual(t["meses_total"], 2)
        self.assertEqual(t["meses_ganados"], sum(m["real"] > 0 for m in t["meses"]))
        acumulado = 1.0
        for m in t["meses"]:
            acumulado *= 1 + m["real"]
        self.assertAlmostEqual(t["acumulado_real"], acumulado - 1, places=12)
        self.assertEqual(t["esperado"], 0.01)
        self.assertGreater(t["avance"], 0)
        self.assertLess(t["avance"], 1)
        self.assertAlmostEqual(t["esperado_a_la_fecha"], 0.01 * t["avance"])

    def test_al_vencer_dice_si_le_gano_a_la_inflacion(self):
        base, repo = preparar()
        guardar(base, origen="usuario", horizonte=3)
        with el(HOY):
            app_planes.cerrar_vencidos(repo, hoy=HOY)
            seguimiento.actualizar(repo, hoy=HOY)
            t = seguimiento.mi_plan(repo, hoy=HOY)[0]
        self.assertIn(t["estado"], ("terminado_gano", "terminado_no_gano"))
        self.assertEqual(t["estado"] == "terminado_gano", t["acumulado_real"] > 0)

    def test_sin_plan_propio_no_hay_tarjeta(self):
        base, repo = preparar()
        guardar(base, origen="sistema")
        with el(HOY):
            self.assertEqual(seguimiento.mi_plan(repo, hoy=HOY), [])


if __name__ == "__main__":
    unittest.main()
