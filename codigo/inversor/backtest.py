"""Prueba histórica mes a mes, sin ver el futuro, con costos.

Una estrategia recibe solo la historia anterior a la fecha de decisión y devuelve {ticker: peso}.
Lo que no se asigna queda en efectivo (letra del Tesoro de EE.UU.).
Cubre la parte en acciones, ETF y oro: bonos y pesos argentinos no tienen historia suficiente.
"""

import statistics
from bisect import bisect_right

from . import comun, db
from .analitica import metricas_serie
from .comun import valor_en

SECTORES = ("XLF", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLE", "XLK", "XLC")


def pesos_base(perfil):
    """Parte de renta variable y oro de la asignación, llevada a 100%."""
    pesos = {t: p for vehiculos in perfil["vehiculos"].values() for t, p in vehiculos.items()}
    total = sum(pesos.values())
    return {t: p / total for t, p in pesos.items()}


def estrategica_fija(historia, base):
    return dict(base)


def tendencia(historia, base):
    """Reduce a la mitad lo que está por debajo de su promedio de 200 días."""
    salida = {}
    for ticker, peso in base.items():
        precios = [p for _, p in historia.get(ticker, [])][-200:]
        debajo = len(precios) == 200 and precios[-1] < sum(precios) / 200
        salida[ticker] = peso / 2 if debajo else peso
    return salida


def momentum_sectores(historia, base, cuantos=4):
    """Reemplaza las acciones por los sectores con mejor puntaje; mantiene el oro."""
    notas = {}
    for s in SECTORES:
        m = metricas_serie(historia.get(s, [])[-260:])
        if m and m["puntaje"] and m["puntaje"] > 0 and m["tendencia"]:
            notas[s] = m["puntaje"]
    oro = base.get("GLD", 0)
    elegidos = sorted(notas, key=lambda s: -notas[s])[:cuantos]
    salida = {s: (1 - oro) / cuantos for s in elegidos}
    if oro:
        salida["GLD"] = oro
    return salida


def solo_sp500(historia, base):
    return {"SPY": 1.0}


ESTRATEGIAS = {
    "estrategica_fija": (
        "Tu asignación fija",
        "Mantiene los pesos del perfil y rebalancea cada mes.",
        estrategica_fija,
    ),
    "tendencia": ("Filtro de tendencia", "Baja a la mitad lo que cae bajo su promedio de 200 días.", tendencia),
    "momentum_sectores": (
        "Rotación de sectores",
        "Cambia cada mes a los 4 sectores con mejor puntaje.",
        momentum_sectores,
    ),
    "sp500": ("Comprar S&P 500", "Referencia: comprar SPY y no tocar.", solo_sp500),
}


def fines_de_mes(serie):
    return [a for (a, _), (b, _) in zip(serie, serie[1:]) if a.month != b.month]


def simular(series, efectivo, decidir, base, costo, fechas):
    """Rendimientos mensuales [(fecha_fin, r)] de una estrategia."""
    previos, salida = {}, []
    for hoy, proximo in zip(fechas, fechas[1:]):
        historia = {}
        for ticker, serie in series.items():
            i = bisect_right(serie, (hoy, float("inf")))  # nada posterior a la fecha de decisión
            historia[ticker] = serie[max(0, i - 260) : i]
        pesos = decidir(historia, base)
        rendimientos = {}
        for ticker in pesos:
            antes, despues = valor_en(series[ticker], hoy), valor_en(series[ticker], proximo)
            rendimientos[ticker] = despues / antes - 1 if antes and despues else 0.0
        rotacion = sum(abs(pesos.get(t, 0) - previos.get(t, 0)) for t in set(pesos) | set(previos))
        liquido = (valor_en(efectivo, hoy) or 0) / 100 / 12
        total = sum(w * rendimientos[t] for t, w in pesos.items()) + (1 - sum(pesos.values())) * liquido
        salida.append((proximo, total - costo * rotacion))
        previos = {t: w * (1 + rendimientos[t]) / (1 + total) for t, w in pesos.items()}
    return salida


def resumen(rendimientos, efectivo):
    valor, pico, caida, curva = 1.0, 1.0, 0.0, []
    excesos = []
    for d, r in rendimientos:
        valor *= 1 + r
        pico = max(pico, valor)
        caida = min(caida, valor / pico - 1)
        curva.append([d.isoformat(), round(valor, 4)])
        excesos.append(r - (valor_en(efectivo, d) or 0) / 100 / 12)
    desvio = statistics.stdev(excesos) if len(excesos) > 2 else 0
    return {
        "cagr": valor ** (12 / len(rendimientos)) - 1,
        "vol": statistics.stdev([r for _, r in rendimientos]) * 12**0.5,
        "caida": caida,
        "sharpe": statistics.mean(excesos) / desvio * 12**0.5 if desvio else None,
        "curva": curva,
    }


def ventanas_ganadas(propia, referencia, largo):
    """Fracción de ventanas móviles en que `propia` termina arriba de `referencia`."""

    def acumulado(tramo):
        v = 1.0
        for _, r in tramo:
            v *= 1 + r
        return v

    total = len(propia) - largo + 1
    if total <= 0:
        return None
    return sum(acumulado(propia[i : i + largo]) > acumulado(referencia[i : i + largo]) for i in range(total)) / total


def correr(base_datos, perfil=None):
    perfil = perfil or comun.perfil()
    base = pesos_base(perfil)
    reglas = perfil["backtest"]
    series = {t: db.leer_serie(base_datos, f"px:{t}") for t in set(base) | set(SECTORES) | {"SPY"}}
    series = {t: s for t, s in series.items() if s}
    efectivo = db.leer_serie(base_datos, "px:^IRX")
    if not base:
        return {
            "estrategias": [],
            "meses": 0,
            "desde": None,
            "nota": "Tu perfil no tiene acciones ni oro: no hay reglas que probar.",
        }
    faltan = [t for t in base if t not in series]
    if faltan or "SPY" not in series:
        return {"estrategias": [], "meses": 0, "desde": None, "nota": f"Faltan series: {', '.join(faltan)}"}
    inicio = max(series[t][0][0] for t in base)  # cuando ya existen todos los vehículos
    fechas = [d for d in fines_de_mes(series["SPY"]) if (d - inicio).days > 300]
    corridas = {
        clave: simular(series, efectivo, funcion, base, reglas["costo_por_operacion_pct"] / 100, fechas)
        for clave, (_, _, funcion) in ESTRATEGIAS.items()
    }
    referencia = corridas["estrategica_fija"]
    caida_referencia = resumen(referencia, efectivo)["caida"]
    salida = []
    for clave, (nombre, descripcion, _) in ESTRATEGIAS.items():
        datos = resumen(corridas[clave], efectivo)
        ganadas = ventanas_ganadas(corridas[clave], referencia, reglas["ventana_meses"])
        es_regla = clave in ("tendencia", "momentum_sectores")
        aprobada = bool(
            es_regla
            and ganadas is not None
            and ganadas * 100 >= reglas["minimo_ventanas_ganadas_pct"]
            and datos["caida"] >= caida_referencia - 0.05
        )
        estado = ("aprobada" if aprobada else "desactivada") if es_regla else "referencia"
        salida.append(
            {
                "clave": clave,
                "nombre": nombre,
                "descripcion": descripcion,
                "estado": estado,
                "ventanas_ganadas": ganadas if es_regla or clave == "sp500" else None,
                "ultimos_3": resumen(corridas[clave][-36:], efectivo)["cagr"],
                **datos,
            }
        )
    return {"estrategias": salida, "meses": len(referencia), "desde": fechas[0].isoformat(), "nota": ""}


def aprobadas(resultado):
    return {e["clave"] for e in resultado["estrategias"] if e["estado"] == "aprobada"}
