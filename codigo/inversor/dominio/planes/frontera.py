"""Fronteras de riesgo/rendimiento de cada perfil para un plazo.

La usan los planes de hoy y la prueba histórica: las dos deciden exactamente igual.

Los dólares sin invertir no son un refugio del optimizador: en pesos reales tienen riesgo propio. Solo entran como
último recurso, cuando ningún reparto sin ellos cabe en el tope de pérdida, o si la configuración lo pide
(`optimizar_dolares`). Dejar sin plan a quien tiene un reparto posible sería peor.
"""

from inversor.dominio.planes import planificador as pl
from inversor.dominio.riesgo.escenarios import CLASES


def _union(limites):
    """Límites más laxos de todos los planes: la grilla se evalúa una vez por plazo."""
    return {
        "max_clase": {c: max(x["max_clase"][c] for x in limites) for c in CLASES},
        "renta_variable": max(x["renta_variable"] for x in limites),
        "argentina": max(x["argentina"] for x in limites),
        "tesoro": max(x["tesoro"] for x in limites),
        "liquidez_minima": min(x["liquidez_minima"] for x in limites),
    }


def _buscar(ev, limites, cfg, preferido, con_dolares):
    """{perfil de riesgo: (límites, repartos evaluados, frontera, chance de perderle a la inflación de cada punto)}."""
    buscados = {n: pl.para_optimizar(lim, con_dolares) for n, lim in limites.items()}
    grilla = cfg["grilla"]
    puntos = pl.grilla(ev, _union(list(buscados.values())), grilla["paso_grueso"])
    salida = {}
    for nombre, lim in limites.items():
        propios = {w: v for w, v in puntos.items() if not pl.cumple(w, buscados[nombre])}
        curva = pl.refinar(propios, ev, buscados[nombre], preferido, grilla["paso_fino"], grilla["vueltas_max"])
        curva = pl.adelgazar(curva, grilla["puntos_frontera_max"])
        salida[nombre] = (lim, propios, curva, {w: ev.prob_perdida(w) for w, _, _ in curva})
    return salida


def _entra(curva, tope):
    return any(riesgo <= tope + 1e-9 for _, _, riesgo in curva)


def fronteras(m, mu, dentro, cfg, perfil, preferido, nivel, topes=None):
    """{perfil de riesgo: (límites, repartos evaluados, frontera, probabilidades)} de un plazo.

    `topes`: {perfil de riesgo: CVaR máximo}. Sin él no hay último recurso."""
    ev = pl.Evaluador(m, mu, nivel)
    limites = {n: pl.limites(p["limites"], perfil, dentro) for n, p in cfg["perfiles"].items()}
    optimizar = cfg.get("optimizar_dolares", False)
    salida = _buscar(ev, limites, cfg, preferido, optimizar)
    if optimizar or not topes:
        return salida
    sin_lugar = {n: limites[n] for n, (_, _, curva, _) in salida.items() if n in topes and not _entra(curva, topes[n])}
    if sin_lugar:
        for nombre, buscado in _buscar(ev, sin_lugar, cfg, preferido, True).items():
            if _entra(buscado[2], topes[nombre]):
                salida[nombre] = buscado
    return salida
