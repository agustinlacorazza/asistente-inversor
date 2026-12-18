"""Criterios y ejecución pura de la prueba histórica walk-forward del planificador."""

import math

from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import huella
from inversor.dominio.planes.historia import MINIMO_DECISIONES
from inversor.dominio.reglas.backtest import (
    ESTRATEGIAS,
    estrategica_fija,
    fines_de_mes,
    pesos_base,
    resumen,
    simular,
    ventanas_ganadas,
)
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.nucleo.fechas import sumar_meses
from inversor.nucleo.formato import num, pct

CHI2_95 = 3.841  # un grado de libertad
MINIMO_INDEPENDIENTES = 20
FACTORES = [round(1 + i / 10, 1) for i in range(21)]  # 1,0 a 3,0
COBERTURA_OBJETIVO = 0.75  # el rango 10-90 debe contener lo realizado al menos 75 % de las veces en la mitad vieja
COBERTURA_MINIMA = 0.70  # y al menos 70 % en la mitad nueva, que no se miró para elegir el factor
PRUEBA = "pesos_reales-1"  # cambia cuando cambia lo que la prueba mide: obliga a repetirla
REGLAS = ("tendencia", "momentum_sectores")


def kupiec(excesos, n, p=0.05):
    """Razón de verosimilitud: ¿la proporción de excesos es compatible con p?"""
    if not n:
        return 0.0
    observada = excesos / n

    def log(prob):
        total = 0.0
        if excesos:
            total += excesos * math.log(prob)
        if n - excesos:
            total += (n - excesos) * math.log(1 - prob)
        return total

    return -2 * (log(p) - log(observada))


def pasa_kupiec(excesos, n, p=0.05):
    """Solo se corrige si hubo de más: menos excesos que los previstos es errar del lado prudente."""
    return not n or excesos / n <= p or kupiec(excesos, n, p) <= CHI2_95


def _cubre(filas, factor):
    """Proporción de filas cuyo realizado cae en el rango 10-90 ensanchado `factor` veces alrededor del esperado."""
    if not filas:
        return 0.0
    dentro = sum(
        f["esperado"] + factor * (f["p10"] - f["esperado"])
        <= f["realizado"]
        <= f["esperado"] + factor * (f["p90"] - f["esperado"])
        for f in filas
    )
    return dentro / len(filas)


def calibrar_rango(con):
    """Regla fija: el menor factor (pasos de 0,1) que lleva la cobertura de la mitad vieja a `COBERTURA_OBJETIVO`.

    Se elige solo con la mitad vieja y se mide en la mitad nueva, para no premiar un ajuste hecho a la medida."""
    mitad = len(con) // 2
    vieja, nueva = con[:mitad], con[mitad:]
    factor = next((x for x in FACTORES if _cubre(vieja, x) >= COBERTURA_OBJETIVO), FACTORES[-1])
    anterior = FACTORES[max(FACTORES.index(factor) - 1, 0)]
    return {
        "factor_rango": factor,
        "cobertura_vieja": _cubre(vieja, factor),
        "cobertura_vieja_sin_un_paso": _cubre(vieja, anterior),
        "cobertura_nueva": _cubre(nueva, factor),
        "cobertura_nueva_sin_ensanchar": _cubre(nueva, 1.0),
    }


def factor_en_vivo(resultado):
    """Cuánto se agrandan los escenarios de un plan: lo que pida el riesgo o el rango, lo que sea mayor."""
    return max(resultado.get("factor", 1.0), resultado.get("factor_rango", 1.0))


def _caida(rendimientos):
    valor, pico, peor = 1.0, 1.0, 0.0
    for r in rendimientos:
        valor *= 1 + r
        pico = max(pico, valor)
        peor = min(peor, valor / pico - 1)
    return peor


def decisiones_desde_historia(historia, perfil, cfg, meses, hasta=None, log=None):
    """Un registro por fin de mes: qué habría decidido cada perfil y qué pasó."""
    if not historia.spy or not historia.ccl or not historia.riesgo_pais or not historia.irx:
        return []
    desde = sumar_meses(historia.inicio(), 12 * cfg["inicio_validacion_anios_despues"])
    preferido = tuple(perfil["asignacion"].get(c, 0) for c in CLASES)
    fines = historia.fines
    salida = []
    for i, t in enumerate(fines):
        if t < desde or i + meses >= len(fines) or (hasta and t > hasta):
            continue
        if log and t.month == 1:
            log(f"  prueba de planes a {meses} meses: {t.year}…")
        decision = historia.decidir(t, meses, preferido)
        if not decision:
            continue
        neto, reales = historia.realizado(decision, meses, fines[i + meses])
        for nombre, plan in decision["planes"].items():
            fila = {"fecha": t, "perfil": nombre, "horizonte": meses, "bonos_reales": reales, **plan}
            if plan["w"] is not None:
                pesos = [(c, w / 100) for c, w in zip(CLASES, plan["w"]) if w]
                if any(neto.get(c) is None for c, _ in pesos) or neto["spy"] is None:
                    continue
                fila["realizado"] = sum(w * neto[c] for c, w in pesos)
                partes = cfg["perfiles"][nombre]["referencia"]
                letra = neto.get("irx", decision["rf"])
                fila["referencia"] = (partes.get("SPY", 0) * neto["spy"] + partes.get("^IRX", 0) * letra) / sum(
                    partes.values()
                )
            salida.append(fila)
    return salida


def resumir(filas, perfil_riesgo, meses, minimo_ganadas):
    """Los criterios del doc 12 §8 para un perfil y un plazo."""
    todas = [f for f in filas if f["perfil"] == perfil_riesgo]
    con = [f for f in todas if f["w"] is not None]
    r = {
        "perfil": perfil_riesgo,
        "horizonte": meses,
        "decisiones": len(con),
        "sin_plan": len(todas) - len(con),
        "factor_rango": 1.0,
        "avisos": [],
    }
    if len(con) < MINIMO_DECISIONES:
        r["estado"] = "sin_validar"
        r["avisos"].append("No hay historia suficiente para probar este plan.")
        return r
    sueltas = con[::meses]

    def excesos(factor):
        return sum(-f["realizado"] > factor * (f["var"] + f["esperado"]) - f["esperado"] for f in sueltas)

    factor = next((x for x in FACTORES if pasa_kupiec(excesos(x), len(sueltas))), FACTORES[-1])
    cobertura = sum(f["p10"] <= f["realizado"] <= f["p90"] for f in con) / len(con)
    rango = calibrar_rango(con)
    ganadas = sum(f["realizado"] > f["referencia"] for f in con) / len(con)
    caida = _caida(f["realizado"] for f in sueltas)
    caida_referencia = _caida(f["referencia"] for f in sueltas)
    pasa_valor = ganadas * 100 >= minimo_ganadas and caida >= caida_referencia - 0.05
    r.update(
        independientes=len(sueltas),
        excesos_var=excesos(1.0),
        kupiec=kupiec(excesos(1.0), len(sueltas)),
        pasa_riesgo=factor == 1.0,
        factor=factor,
        cobertura=cobertura,
        **rango,
        pasa_cobertura=rango["cobertura_nueva"] >= COBERTURA_MINIMA,
        ganadas=ganadas,
        pasa_valor=pasa_valor,
        caida=caida,
        caida_referencia=caida_referencia,
        medio=sum(f["realizado"] for f in con) / len(con),
        medio_referencia=sum(f["referencia"] for f in con) / len(con),
        peor=min(f["realizado"] for f in con),
        con_bonos_reales=sum(f["bonos_reales"] for f in con),
        desde=con[0]["fecha"].isoformat(),
        hasta=con[-1]["fecha"].isoformat(),
    )
    if factor != 1.0:
        r["avisos"].append(
            f"En la prueba histórica las pérdidas superaron lo previsto: los escenarios se agrandan "
            f"{num(factor, 1)} veces."
        )
    if rango["factor_rango"] > 1.0:
        r["avisos"].append(
            f"En la prueba, el rango del 10 al 90 acertó {pct(cobertura, 0)} de las veces (se espera 80%): "
            f"se lo ensancha {num(rango['factor_rango'], 1)} veces."
        )
    if not r["pasa_cobertura"]:
        r["avisos"].append(
            f"Aun ensanchado, el rango del 10 al 90 acertó {pct(rango['cobertura_nueva'], 0)} de las veces en los "
            f"períodos más recientes (se espera {pct(COBERTURA_MINIMA, 0)} o más): el rango es poco confiable."
        )
    if not pasa_valor:
        r["avisos"].append(
            f"En la prueba no mostró ventaja sobre su referencia (le ganó {pct(ganadas, 0)} de las "
            "veces): usalo como control de riesgo, no para ganar más."
        )
    if len(sueltas) < MINIMO_INDEPENDIENTES:
        r["avisos"].append(f"Solo {len(sueltas)} períodos independientes en la prueba: evidencia débil.")
    r["estado"] = (
        "inclinaciones_apagadas"
        if not pasa_valor
        else "evidencia_debil"
        if len(sueltas) < MINIMO_INDEPENDIENTES
        else "aprobado"
    )
    return r


def probar_reglas_desde_series(series, efectivo, perfil, meses):
    """Tendencia y rotación a este plazo, contra la asignación fija (sin ver el futuro y con costos)."""
    pesos = pesos_base(perfil)
    series = {t: s for t, s in series.items() if s}
    nada = {n: {"aprobada": False, "exceso_anual": None, "ventanas_ganadas": None} for n in REGLAS}
    if not pesos or any(t not in series for t in pesos) or "SPY" not in series:
        return nada
    inicio = max(series[t][0][0] for t in pesos)
    fechas = [d for d in fines_de_mes(series["SPY"]) if (d - inicio).days > 300]
    if len(fechas) < MINIMO_DECISIONES:
        return nada
    costo = perfil["backtest"]["costo_por_operacion_pct"] / 100
    minimo = perfil["backtest"]["minimo_ventanas_ganadas_pct"]
    fija = simular(series, efectivo, estrategica_fija, pesos, costo, fechas)
    base_fija = resumen(fija, efectivo)
    salida = {}
    for nombre in REGLAS:
        propia = simular(series, efectivo, ESTRATEGIAS[nombre][2], pesos, costo, fechas)
        datos = resumen(propia, efectivo)
        ganadas = ventanas_ganadas(propia, fija, meses)
        exceso = datos["cagr"] - base_fija["cagr"]
        salida[nombre] = {
            "ventanas_ganadas": ganadas,
            "exceso_anual": exceso,
            "aprobada": bool(
                ganadas is not None
                and ganadas * 100 >= minimo
                and exceso > 0
                and datos["caida"] >= base_fija["caida"] - 0.05
            ),
        }
    return salida


def parametros(perfil, cfg):
    """Huella de todo lo que, si cambia, obliga a correr la prueba de nuevo."""
    return huella(
        {
            "motor": pl.VERSION_MOTOR,
            "prueba": PRUEBA,
            "cfg": cfg,
            "perfil": {
                k: perfil.get(k) for k in ("asignacion", "vehiculos", "limites", "bonos", "backtest", "proyecciones")
            },
        }
    )


def correr_desde_historia(historia, series_reglas, efectivo, hoy, perfil, cfg, log=print):
    """Ejecución pura de la prueba completa a partir de datos ya cargados."""
    resultados, reglas, factor = [], {}, {}
    for meses in cfg["horizontes"]:
        filas = decisiones_desde_historia(historia, perfil, cfg, meses, log=log)
        for nombre in cfg["perfiles"]:
            resultados.append(resumir(filas, nombre, meses, perfil["backtest"]["minimo_ventanas_ganadas_pct"]))
        reglas[str(meses)] = probar_reglas_desde_series(series_reglas, efectivo, perfil, meses)
        factor[str(meses)] = max([factor_en_vivo(r) for r in resultados if r["horizonte"] == meses] or [1.0])
    estados = {r["estado"] for r in resultados}
    estado = next(e for e in ("sin_validar", "inclinaciones_apagadas", "evidencia_debil", "aprobado") if e in estados)
    return {
        "estado": estado,
        "fecha": hoy.isoformat(),
        "version_motor": pl.VERSION_MOTOR,
        "mundo": "pesos_reales" if historia.real else "dolares",
        "parametros": parametros(perfil, cfg),
        "resultados": resultados,
        "reglas": reglas,
        "factor": factor,
        "inclinaciones_apagadas": any(not r.get("pasa_valor", False) for r in resultados),
        "prima": cfg["prima_acciones"]["valor_anual_pct"],
        "notas": [
            "La parte argentina tiene poca historia y cambios de reglas: evidencia débil.",
            "Antes de 2021 los bonos son sintéticos y las letras se toman a la tasa BADLAR.",
            "La prima de las acciones es la de hoy en todo el pasado: puede favorecer al resultado.",
        ],
    }
