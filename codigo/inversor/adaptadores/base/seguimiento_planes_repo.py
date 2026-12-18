"""Seguimiento mes a mes de los planes que la persona sigue, y un plan seguido por plazo. Solo se agregan filas."""

import json
import sqlite3

from inversor.adaptadores.base.migraciones import ahora


def guardar_seguimiento_mensual(base: sqlite3.Connection, plan_id: int, filas: list[dict]) -> None:
    """Agrega los meses que todavía no están. Un mes con inflación estimada no se pisa: si después sale el dato del
    INDEC se agrega otra fila y la lectura usa la del INDEC."""
    with base:
        base.executemany(
            "INSERT OR IGNORE INTO seguimiento_mensual "
            "(plan_id, mes, r_pesos, inflacion, fuente_inflacion, real, creado) VALUES (?,?,?,?,?,?,?)",
            [
                (plan_id, f["mes"], f["r_pesos"], f["inflacion"], f["fuente_inflacion"], f["real"], ahora())
                for f in filas
            ],
        )


def leer_seguimiento_mensual(base: sqlite3.Connection, plan_id: int) -> list[dict]:
    """Un registro por mes, con el dato del INDEC si ya está y la estimación si no."""
    filas = base.execute(
        "SELECT mes, r_pesos, inflacion, fuente_inflacion, real FROM seguimiento_mensual WHERE plan_id=? "
        "ORDER BY mes, id",
        (plan_id,),
    )
    por_mes: dict[str, dict] = {}
    for mes, r_pesos, inflacion, fuente, real in filas:
        previo = por_mes.get(mes)
        if previo is None or fuente == "indec":
            por_mes[mes] = {
                "mes": mes,
                "r_pesos": r_pesos,
                "inflacion": inflacion,
                "fuente_inflacion": fuente,
                "real": real,
            }
    return [por_mes[m] for m in sorted(por_mes)]


def reemplazar_anteriores(base: sqlite3.Connection, plan_id: int) -> int:
    """Un plan seguido por plazo: el nuevo reemplaza a los anteriores del mismo plazo. Devuelve cuántos reemplazó."""
    nuevo = base.execute("SELECT horizonte_meses, origen, fecha FROM planes WHERE id=?", (plan_id,)).fetchone()
    if not nuevo or nuevo[1] == "sistema":
        return 0
    anteriores = [
        f[0]
        for f in base.execute(
            "SELECT id FROM planes WHERE horizonte_meses=? AND origen!='sistema' AND estado!='sin_plan' AND id<? "
            "AND id NOT IN (SELECT plan_id FROM planes_reemplazados)",
            (nuevo[0], plan_id),
        )
    ]
    with base:
        base.executemany(
            "INSERT INTO planes_reemplazados (plan_id, reemplazado_por, fecha, creado) VALUES (?,?,?,?)",
            [(a, plan_id, nuevo[2], ahora()) for a in anteriores],
        )
    return len(anteriores)


def planes_seguidos(base: sqlite3.Connection) -> list[dict]:
    """Los planes que la persona sigue, uno por plazo (los del sistema se guardan solo para medir el acierto)."""
    filas = base.execute(
        "SELECT p.id, p.horizonte_meses, p.perfil_riesgo, p.fecha, p.monto_ars, p.origen, p.json, r.fecha_cierre, "
        "r.resultado_usd FROM planes p LEFT JOIN plan_resultados r ON r.plan_id=p.id "
        "WHERE p.origen!='sistema' AND p.estado!='sin_plan' "
        "AND p.id NOT IN (SELECT plan_id FROM planes_reemplazados) ORDER BY p.horizonte_meses, p.id"
    )
    return [
        {
            "id": i,
            "horizonte": h,
            "perfil": perfil,
            "fecha": fecha,
            "monto": monto,
            "origen": origen,
            "plan": json.loads(texto),
            "cerrado": cierre,
            "resultado_usd": resultado,
        }
        for i, h, perfil, fecha, monto, origen, texto, cierre, resultado in filas
    ]
