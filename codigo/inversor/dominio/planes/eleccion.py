"""La regla que elige el reparto de un plan de plazo, igual en «Planes», «Decidir hoy» y la prueba histórica."""

from inversor.dominio.planes import planificador as pl


def no_menos_riesgoso(elegido, otro, tope, p_max, probs, piso, limites):
    """El reparto de «Alto», o el de «Moderado» (`otro`) cuando ninguno llega a su chance máxima y el propio quedó más
    cauto sin rendir más.

    Los límites más anchos de «Alto» dejan armar repartos apenas más prudentes, y «Moderado» no puede salir con más
    riesgo que «Alto». El otro se toma solo si además cabe en el tope, el piso y los límites de «Alto». Los dos son
    `(w, esperado, cvar)`."""
    if elegido is None or otro is None or p_max is None or probs.get(tuple(elegido[0]), 1.0) <= p_max + 1e-9:
        return elegido
    peor = otro[2] > elegido[2] + 1e-9 and otro[1] >= elegido[1] - 1e-12
    cabe = otro[2] <= tope + 1e-9 and (piso is None or otro[1] >= piso - 1e-9) and not pl.cumple(otro[0], limites)
    return otro if peor and cabe else elegido


def _eleccion(paquete, plan, h, tope):
    """(elegido `(w, esperado, cvar)` o `None`, {reparto: chance de perderle a la inflación}, curva, robustez)."""
    topes = paquete["topes"][plan][h]
    puntos = paquete["frontera"][plan][h]
    curva = [(p["w"], p["esperado"], p["cvar"]) for p in puntos]
    probs = {tuple(p["w"]): p["prob"] for p in puntos if "prob" in p}
    robustez = paquete.get("robustez_por_plazo", {}).get(h, paquete["robustez"])
    elegido = pl.elegir(curva, tope, robustez, topes.get("prob_max"), probs, topes.get("piso")) if curva else None
    return elegido, probs, curva, robustez


def elegir_reparto(paquete, plan, h, tope):
    """El reparto de un plan de plazo: `(w, "")` o `(None, motivo)` si ninguno cumple.

    Es la única regla de elección: la usan «Planes» (`calcular`) y «Decidir hoy» (`decision.reparto_de_decision`),
    con el mismo riesgo aceptado, la misma chance máxima de perder (`prob_max`) y el mismo piso."""
    elegido, probs, curva, robustez = _eleccion(paquete, plan, h, tope)
    if plan == "alto" and elegido is not None and h in paquete["frontera"].get("moderado", {}):
        topes = paquete["topes"]["alto"][h]
        otro, probs_otro, _, _ = _eleccion(paquete, "moderado", h, paquete["topes"]["moderado"][h]["defecto"])
        elegido = no_menos_riesgoso(
            elegido,
            otro,
            tope,
            topes.get("prob_max"),
            {**probs_otro, **probs},
            topes.get("piso"),
            paquete["limites"]["alto"][h],
        )
    if elegido is not None:
        return elegido[0], ""
    motivo = ((paquete.get("plan") or {}).get(plan) or {}).get(h, {}).get("motivo") or (
        "Ningún reparto cumple el riesgo pedido."
    )
    if curva and pl.elegir(curva, tope, robustez) is not None:
        motivo = (
            "Ningún reparto dentro del riesgo aceptado espera ganarle a la inflación ni rendir más que "
            "lo más seguro: hoy no hay una inversión que lo justifique."
        )
    return None, motivo
