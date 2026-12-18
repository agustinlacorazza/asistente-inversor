"""Un plan medido contra la inflación: rendimiento esperado en pesos y sobre el aumento de precios del plazo."""

from inversor.dominio.riesgo.escenarios import CLASES


def real_por_clase(paquete, h):
    """Rendimiento esperado de cada clase en pesos y sobre la inflación del plazo: (lista por CLASES, macro) o None.

    Un activo en dólares rinde en pesos `(1 + r) × (1 + suba del dólar)`; uno en pesos no depende del dólar y se
    mide con su tasa en pesos. Todo se deflacta con la inflación esperada del plazo.

    Conservador: el dólar a lo sumo acompaña a la inflación (tipo de cambio real constante). Desde 2021 el peso se
    apreció en términos reales; suponer que el dólar le gana a la inflación inflaría lo que se muestra."""
    macro = (paquete.get("macro") or {}).get(h)
    if not macro:
        return None
    inf = macro["inflacion"]
    dolar = min(macro["dolar"], inf)
    mu = paquete["esperado"][h]
    r_pesos = paquete.get("r_pesos", {}).get(h, {})
    salida = []
    for k, c in enumerate(CLASES):
        if c in ("pesos", "liquidez"):
            tickers = next((d.get(c) for d in _dentro_de_algun_plan(paquete["dentro_de_clase"], h) if d.get(c)), {})
            tasas = [(q, r_pesos[t]) for t, q in tickers.items() if t in r_pesos]
            total = sum(q for q, _ in tasas)
            if total:
                bruto = sum(q * r for q, r in tasas) / total
                salida.append((1 + bruto) / (1 + inf) - 1)
                continue
        salida.append((1 + mu[k]) * (1 + dolar) / (1 + inf) - 1)
    return salida, {"inflacion": inf, "dolar": dolar, "supuesto": "el dólar acompaña a la inflación"}


def en_pesos_reales(paquete, h, w, esperado_usd, escenarios):
    """El plan medido contra la inflación: {esperado, prob_perder, inflacion, dolar, supuesto} en pesos reales.

    Es una estimación: se ignora la correlación entre el dólar y los activos. None si falta la macro del plazo."""
    base = real_por_clase(paquete, h)
    if base is None:
        return None
    por_clase, macro = base
    wf = [x / 100 for x in w]  # los repartos viajan en puntos porcentuales
    esperado = sum(wf[k] * por_clase[k] for k in range(len(wf)))
    rets = [sum(wf[k] * fila[k] for k in range(len(wf))) for fila in escenarios["R"]]
    perder = sum(p for r, p in zip(rets, escenarios["p"]) if r - esperado_usd + esperado < 0)
    return {"esperado": esperado, "prob_perder": perder, **macro}


def _dentro_de_algun_plan(dentro, h):
    for plan in dentro.values():
        if h in plan:
            yield plan[h]


def macro_del_plazo(dia, meses):
    """Inflación y suba del dólar que el modelo espera hasta el plazo: para medir contra la inflación."""
    inflacion = (1 + dia.inflacion_mensual) ** meses - 1
    escenarios = dia.escenarios_dolar(meses)
    return {
        "inflacion": inflacion,
        "dolar": sum(q * d for _, q, d in escenarios),
        "escenarios": [{"nombre": n, "p": q, "suba": d} for n, q, d in escenarios],
        "fuente": "REM del BCRA (inflación mensual esperada) y escenarios del dólar de planes.json y del perfil",
    }
