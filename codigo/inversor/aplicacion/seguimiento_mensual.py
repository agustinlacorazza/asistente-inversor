"""Seguimiento de los planes que la persona sigue: mes a mes contra la inflación y contra lo previsto."""

from inversor.aplicacion.planes import _mercado_seguimiento, _perfil, disparadores_planes
from inversor.dominio.planes.escenarios_reales import mensual
from inversor.dominio.planes.seguimiento_mensual import filas_del_plan
from inversor.nucleo.fechas import a_fecha, sumar_meses
from inversor.nucleo.fechas import hoy as hoy_actual


def _inflacion_publicada(mercado):
    return mensual(mercado.serie("bcra:inflacion_mensual"))


def _estimada_mensual(perfil):
    return (1 + perfil["proyecciones"]["inflacion_largo_plazo_pct"] / 100) ** (1 / 12) - 1


def actualizar(repo, hoy=None):
    """Agrega los meses terminados de cada plan seguido. Lo ya guardado no se toca. Devuelve cuántos planes midió."""
    hoy = hoy or hoy_actual()
    mercado = _mercado_seguimiento(repo)
    publicada, estimada = _inflacion_publicada(mercado), _estimada_mensual(_perfil())
    medidos = 0
    for p in repo.planes_seguidos():
        filas = filas_del_plan(
            {**p["plan"], "fecha": p["fecha"]},
            repo.posiciones_de_plan(p["id"]),
            mercado,
            publicada,
            estimada,
            hoy,
        )
        if filas:
            repo.guardar_seguimiento_mensual(p["id"], filas)
            medidos += 1
    return medidos


def _estado(terminado, acumulado_real, revisar):
    if terminado:
        return "terminado_gano" if acumulado_real > 0 else "terminado_no_gano"
    return "para_revisar" if revisar else "en_curso"


def mi_plan(repo, hoy=None):
    """Una tarjeta por plazo con el plan que se sigue: cuánto le ganó a la inflación y cómo va contra lo previsto."""
    hoy = hoy or hoy_actual()
    avisos = disparadores_planes(repo, hoy=hoy)
    tarjetas = []
    for p in repo.planes_seguidos():
        plan = p["plan"]
        desde = a_fecha(p["fecha"])
        fin = sumar_meses(desde, p["horizonte"])
        meses = repo.leer_seguimiento_mensual(p["id"])
        acumulado = 1.0
        for m in meses:
            acumulado *= 1 + m["real"]
        avance = min(max((hoy - desde).days / (fin - desde).days, 0.0), 1.0)
        previsto = plan.get("real") or {}
        esperado = previsto.get("esperado")
        revisar = [d["texto"] for d in avisos if d["plan_id"] == p["id"]]
        tarjetas.append(
            {
                "plan_id": p["id"],
                "perfil": p["perfil"],
                "horizonte": p["horizonte"],
                "desde": desde.isoformat(),
                "hasta": fin.isoformat(),
                "monto": p["monto"],
                "estado": _estado(fin <= hoy, acumulado - 1, revisar),
                "meses": meses,
                "meses_total": len(meses),
                "meses_ganados": sum(m["real"] > 0 for m in meses),
                "acumulado_real": acumulado - 1,
                "avance": avance,
                "esperado": esperado,
                "esperado_a_la_fecha": None if esperado is None else esperado * avance,
                "p10": previsto.get("p10"),
                "p90": previsto.get("p90"),
                "revisar": revisar,
            }
        )
    return tarjetas
