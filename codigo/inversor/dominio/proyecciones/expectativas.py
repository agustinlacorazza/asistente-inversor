"""Rendimiento esperado en dólares al horizonte, por fórmula."""

from datetime import timedelta

from inversor.nucleo.fechas import valor_en


def tasa_libre(irx_pct, meses):
    """`irx_pct`: letra del Tesoro de EE.UU. a 3 meses, en % anual."""
    return (1 + irx_pct / 100) ** (meses / 12) - 1


def beta(serie, mercado, hasta, anios=3):
    """Beta semanal de `anios` años contra el mercado, llevada hacia 1 (Blume). None con menos de un año."""
    desde = hasta - timedelta(days=int(365 * anios))
    semanas = {}
    for d, v in serie:
        if desde <= d <= hasta:
            semanas[d.isocalendar()[:2]] = (d, v)
    puntos = [(v, valor_en(mercado, d)) for d, v in semanas.values()]
    pares = [(a1 / a0 - 1, m1 / m0 - 1) for (a0, m0), (a1, m1) in zip(puntos, puntos[1:]) if m0 and m1]
    if len(pares) < 52:
        return None
    media_a = sum(a for a, _ in pares) / len(pares)
    media_m = sum(m for _, m in pares) / len(pares)
    varianza = sum((m - media_m) ** 2 for _, m in pares)
    if not varianza:
        return None
    cruda = sum((a - media_a) * (m - media_m) for a, m in pares) / varianza
    return 0.67 * cruda + 0.33


def accion(rf, beta_ajustada, prima_anual, meses, costo, inclinacion=0.0):
    """rf + β·π·h + τ − c. Sin prima con fuente (None), la acción rinde la tasa sin riesgo."""
    premio = beta_ajustada * prima_anual * meses / 12 if prima_anual is not None else 0.0
    return rf + premio + inclinacion - costo


def ccl_escenarios(probabilidades, meses, inflacion_mensual, techo, salto):
    """[(nombre, probabilidad, suba del dólar hasta el horizonte)].

    Las probabilidades del perfil son **anuales**. Los escenarios de ruptura (ir al techo de la banda, salto)
    se escalan al plazo: a 3 meses pesan un cuarto que a 12. El resto lo absorbe el escenario base, en que el
    dólar acompaña a la inflación. Así la suba esperada a corto plazo queda cerca de la inflación esperada y no
    de la mitad del camino hacia el techo de la banda. A 12 meses el reparto es el del perfil."""
    suba = {
        "acompaña_inflacion": (1 + inflacion_mensual) ** meses - 1,
        "va_al_techo_de_banda": max(techo, 0.0),
        "salto_cambiario": max(techo, salto),
    }
    total = sum(probabilidades.values())
    escala = min(1.0, meses / 12)
    base = "acompaña_inflacion"
    reparto = {n: (probabilidades[n] / total) * (escala if n != base else 1.0) for n in probabilidades if n in suba}
    if base in reparto:
        reparto[base] = 1 - sum(q for n, q in reparto.items() if n != base)
    return [(n, q, suba[n]) for n, q in reparto.items()]


def pesos_en_dolares(r_pesos, escenarios, costo):
    return sum(q * ((1 + r_pesos) / (1 + d) - 1) for _, q, d in escenarios) - costo


def rendimiento_caucion(tna, meses):
    """Caución a 7 días renovada hasta el horizonte. `tna` en tanto por uno."""
    return (1 + tna * 7 / 365) ** (365 / 12 * meses / 7) - 1


def perdida_esperada(probabilidad_anual, recupero, meses):
    return (1 - (1 - probabilidad_anual) ** (meses / 12)) * (1 - recupero)
