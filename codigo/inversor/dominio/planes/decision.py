"""«Decidir hoy» por plazo (G23, H7): qué reparto usa cada clave del contexto y si está justificado.

Las cinco claves reales son `largo` (12 meses), `moderado_3`, `moderado_6`, `alto_3` y `alto_6`. Cada una usa la matriz
de escenarios de su plazo ("3", "6" o "12" del paquete). El reparto de las claves de plazo sale de la misma función que
usa «Planes» (`calculo.elegir_reparto`, con el mismo `p_max` y el mismo piso): no hay una segunda copia de la regla.
"""

from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import elegir_reparto, evaluar
from inversor.dominio.riesgo.escenarios import CLASES

CLAVES_DECISION = {
    "largo": ("largo", 12),
    "moderado_3": ("moderado", 3),
    "moderado_6": ("moderado", 6),
    "alto_3": ("alto", 3),
    "alto_6": ("alto", 6),
}
SIN_CAUCION = "Sin tasa de caución ni BADLAR: no hay con qué armar el plan."
SIN_PLAN = "No hay planes generados para este plazo: generalos desde Planes."
PLAN_INCOMPLETO = "El paquete de planes está incompleto para este plazo: generalo de nuevo desde Planes."
LARGO_NO_JUSTIFICADO = (
    "Tu asignación de largo plazo espera ganarle menos a la inflación que quedarte en liquidez. "
    "Es tu política: no se cambia, pero hoy no hay una razón de rendimiento que la justifique."
)
LARGO_PIERDE_A_LA_INFLACION = "Tu asignación de largo plazo espera rendir menos que la inflación."
LARGO_SIN_ESCENARIOS = "No se pudo comprobar tu asignación de largo plazo: faltan los escenarios a 12 meses."
TOLERANCIA_PISO = 1e-6  # los escenarios `R` van redondeados a 6 decimales: con datos reales el esperado difiere un poco
_I_PESOS, _I_LIQUIDEZ = CLASES.index("pesos"), CLASES.index("liquidez")


def plan_y_horizonte(clave):
    """('moderado', 6) para 'moderado_6'; None si la clave no es una de las cinco reales."""
    return CLAVES_DECISION.get(clave) if isinstance(clave, str) else None


def reparto_sin_nada():
    """100 % liquidez: lo único que se propone cuando no hay plan (sin plan generado o sin caución)."""
    return [0.0] * _I_LIQUIDEZ + [100.0]


def entrada_sin_plan(clave):
    """Lo que vale para una clave de plazo cuando el paquete no tiene ese plan: liquidez y el motivo, nunca la
    asignación estratégica en silencio (falla H7)."""
    plan, meses = CLAVES_DECISION[clave]
    return {
        "clave": clave,
        "plan": plan,
        "meses": meses,
        "pesos_clase": reparto_sin_nada(),
        "dentro_de_clase": {},
        "justificado": False,
        "motivo": SIN_PLAN,
        "origen": "sin_datos",
    }


def mu_del_mundo(paquete, h):
    """Rendimiento esperado por clase con el que se elige y se mide: pesos reales si hay inflación histórica."""
    real = (paquete.get("esperado_real") or {}).get(h)
    return real if real else (paquete.get("esperado") or {}).get(h)


def escenarios_del_mundo(paquete, h):
    return (paquete.get("escenarios_real") or {}).get(h) or (paquete.get("escenarios") or {}).get(h)


def piso_del_plan(paquete, plan, h):
    """Piso de rendimiento del plan. Los de plazo lo traen en `topes`; `largo` no (el paquete no se toca) y se
    calcula igual: lo mínimo que tiene que esperar es no perderle a la inflación ni rendir menos que la liquidez."""
    guardado = ((paquete.get("topes") or {}).get(plan) or {}).get(h, {}).get("piso")
    if guardado is not None:
        return float(guardado)
    mu = mu_del_mundo(paquete, h)
    dentro = ((paquete.get("dentro_de_clase") or {}).get(plan) or {}).get(h) or {}
    return None if mu is None else float(pl.piso_de_rendimiento(mu, dentro))


def reparto_refugio(paquete, plan, h):
    """Reparto cuando ningún plan pasa el piso o el riesgo aceptado (determinista, sin renta variable).

    Entre `liquidez` y `pesos` gana la de mayor rendimiento real esperado (empate: liquidez). Si gana `pesos`, se llena
    hasta lo que permiten el máximo de la clase, el tope de deuda del Tesoro, el de Argentina y la liquidez mínima, y el
    resto va a liquidez. None si no hay caución: no se inventa una."""
    dentro = paquete["dentro_de_clase"][plan][h]
    if "liquidez" not in dentro:
        return None
    mu = mu_del_mundo(paquete, h)
    w = reparto_sin_nada()
    if "pesos" in dentro and mu is not None and mu[_I_PESOS] > mu[_I_LIQUIDEZ]:
        lim = paquete["limites"][plan][h]
        en_pesos = max(
            0.0,
            min(lim["max_clase"]["pesos"], lim["tesoro"], lim["argentina"], 100 - lim["liquidez_minima"]),
        )
        w[_I_PESOS], w[_I_LIQUIDEZ] = float(en_pesos), 100.0 - float(en_pesos)
    return w


def _reparto_largo(paquete, h):
    w = paquete.get("largo")
    if not isinstance(w, (list, tuple)) or len(w) != len(CLASES):
        return {"pesos_clase": None, "justificado": False, "motivo": PLAN_INCOMPLETO, "origen": "sin_datos"}
    w = [float(x) for x in w]
    escenarios, piso = escenarios_del_mundo(paquete, h), piso_del_plan(paquete, "largo", h)
    if not escenarios or piso is None:
        return {"pesos_clase": w, "justificado": False, "motivo": LARGO_SIN_ESCENARIOS, "origen": "estrategia"}
    esperado = evaluar(escenarios, w, paquete["nivel"])["esperado"]
    if esperado >= piso - 1e-9:
        return {"pesos_clase": w, "justificado": True, "motivo": "", "origen": "estrategia"}
    motivo = LARGO_NO_JUSTIFICADO if piso > 0 else LARGO_PIERDE_A_LA_INFLACION
    return {"pesos_clase": w, "justificado": False, "motivo": motivo, "origen": "estrategia"}


def reparto_de_decision(paquete, clave):
    """{pesos_clase, justificado, motivo, origen} de una clave. `pesos_clase` en puntos, en el orden de CLASES.

    `origen`: `plan` (el que elige «Planes»), `refugio` (ningún plan pasa el piso), `estrategia` (largo plazo: la
    asignación de la persona, nunca se reemplaza) o `sin_datos` (sin caución o paquete incompleto)."""
    plan, meses = CLAVES_DECISION[clave]
    h = str(meses)
    try:
        if plan == "largo":
            return _reparto_largo(paquete, h)
        tope = paquete["topes"][plan][h]["defecto"]
        w, motivo = elegir_reparto(paquete, plan, h, tope)
        if w is not None:
            return {"pesos_clase": [float(x) for x in w], "justificado": True, "motivo": "", "origen": "plan"}
        refugio = reparto_refugio(paquete, plan, h)
    except (KeyError, TypeError, IndexError, ValueError):
        return {"pesos_clase": None, "justificado": False, "motivo": PLAN_INCOMPLETO, "origen": "sin_datos"}
    if refugio is None:
        return {"pesos_clase": None, "justificado": False, "motivo": SIN_CAUCION, "origen": "sin_datos"}
    return {"pesos_clase": refugio, "justificado": False, "motivo": motivo, "origen": "refugio"}


def controles_de_riesgo(entrada, esperado, cvar):
    """Infracciones de piso y de riesgo aceptado de un reparto ya ajustado (la IA puede subir renta variable dentro de
    su banda): `[{clave, valor, limite, texto}]`. Solo para un plan de plazo justificado: el refugio y `largo` no tienen
    un tope contra el cual medir; un `None` no se inventa."""
    salida = []
    if entrada.get("clave") == "largo" or not entrada.get("justificado"):
        return salida
    piso, tope = entrada.get("piso"), entrada.get("tope")
    if piso is not None and esperado < piso - TOLERANCIA_PISO:
        salida.append(
            {
                "clave": "piso",
                "valor": esperado,
                "limite": piso,
                "texto": "Con estos ajustes el reparto espera menos que la inflación o que quedarte en liquidez.",
            }
        )
    if tope is not None and cvar > tope + 1e-9:
        salida.append(
            {
                "clave": "cvar",
                "valor": cvar,
                "limite": tope,
                "texto": "Con estos ajustes la pérdida en el peor 5 % supera el riesgo aceptado del plan.",
            }
        )
    return salida


def clave_valida(clave):
    return plan_y_horizonte(clave) is not None
