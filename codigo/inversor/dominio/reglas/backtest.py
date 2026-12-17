"""Prueba histórica mes a mes con rezagos de publicación, bootstrap estacionario y criterio Holm."""

from __future__ import annotations

import json
import statistics
from bisect import bisect_right
from typing import Any

import numpy as np

from inversor.dominio.mercado.rezagos import disponible_en
from inversor.dominio.reglas.ampliadas import (
    armar_decisor_regla_ampliada,
    carry_pesos,
    reparto_igual,
    seleccionar_pesos_valor_bonos,
    valor_bonos,
)
from inversor.dominio.reglas.criterio import (
    ajuste_holm,
    evaluar_criterio_regla,
    p_valor_bootstrap_estacionario,
)
from inversor.dominio.renta_variable.metricas import metricas_serie
from inversor.nucleo.fechas import valor_en
from inversor.nucleo.huella import huella_json

__all_reexport = (seleccionar_pesos_valor_bonos, evaluar_criterio_regla)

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
    "carry_pesos": (
        "Carry en pesos",
        "Inclina +5 pp a pesos cuando la tasa real supera el mínimo y la brecha se mantiene acotada.",
        carry_pesos,
    ),
    "valor_bonos": (
        "Valor en bonos",
        "Sobrepondera el tercio de bonos con mayor spread por duración respecto a la mediana 12m.",
        valor_bonos,
    ),
    "reparto_igual": ("Reparto igual (1/N)", "Referencia de pesos iguales entre clases/instrumentos.", reparto_igual),
}
_CLAVES_CLASICAS = ("estrategica_fija", "tendencia", "momentum_sectores", "sp500")
_REGLAS_CLASICAS = ("tendencia", "momentum_sectores")
_REGLAS_AMPLIADAS = ("tendencia", "momentum_sectores", "carry_pesos", "valor_bonos")


def fines_de_mes(serie):
    return [a for (a, _), (b, _) in zip(serie, serie[1:]) if a.month != b.month]


def simular(
    series,
    efectivo,
    decidir,
    base,
    costo,
    fechas,
    *,
    reglas_publicacion=None,
    feriados=frozenset(),
):
    """Rendimientos mensuales [(fecha_fin, r)] de una estrategia aplicando rezagos de publicación si hay."""
    previos, salida = {}, []
    for hoy, proximo in zip(fechas, fechas[1:]):
        historia = {}
        for ticker, serie in series.items():
            i = bisect_right(serie, (hoy, float("inf")))
            tramo = serie[max(0, i - 270) : i]
            if reglas_publicacion:
                historia[ticker] = disponible_en(f"px:{ticker}", tramo, hoy, reglas_publicacion, feriados)[-260:]
            else:
                historia[ticker] = tramo[-260:]
        pesos = decidir(historia, base)
        rendimientos = {}
        for ticker in pesos:
            antes, despues = valor_en(series[ticker], hoy), valor_en(series[ticker], proximo)
            rendimientos[ticker] = despues / antes - 1 if antes and despues else 0.0
        rotacion = sum(abs(pesos.get(t, 0) - previos.get(t, 0)) for t in set(pesos) | set(previos))
        i_ef = bisect_right(efectivo, (hoy, float("inf")))
        tramo_ef = efectivo[max(0, i_ef - 30) : i_ef]
        efectivo_disp = (
            disponible_en("px:^IRX", tramo_ef, hoy, reglas_publicacion, feriados) if reglas_publicacion else tramo_ef
        )
        liquido = (valor_en(efectivo_disp, hoy) or 0) / 100 / 12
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


def _parametros_regla(clave: str, perfil: dict[str, Any]) -> dict[str, Any]:
    bt = perfil.get("backtest", {})
    reglas_cfg = perfil.get("reglas") or {}
    if clave == "tendencia":
        return {"regla": clave, "dias_media": 200, "costo_pct": bt.get("costo_por_operacion_pct")}
    if clave == "carry_pesos":
        cp = dict(reglas_cfg.get("carry_pesos") or {})
        return {"regla": clave, **cp, "costo_pct": bt.get("costo_por_operacion_pct")}
    if clave == "valor_bonos":
        vb = dict(reglas_cfg.get("valor_bonos") or {})
        return {"regla": clave, **vb, "costo_pct": bt.get("costo_por_operacion_pct")}
    return {"regla": clave, "ventana_dias": 260, "sectores": 4, "costo_pct": bt.get("costo_por_operacion_pct")}


def _correr_carry_o_valor(
    clave: str,
    funcion: Any,
    series: dict[str, Any],
    efectivo: Any,
    base: dict[str, float],
    costo: float,
    fechas: list[Any],
    perfil: dict[str, Any],
    contexto_ampliado: dict[str, Any] | None,
    reglas_publicacion: Any,
    feriados: Any,
) -> list[tuple[Any, float]]:
    decisor = (
        armar_decisor_regla_ampliada(clave, funcion, perfil, contexto_ampliado)
        if clave in ("carry_pesos", "valor_bonos")
        else funcion
    )
    return simular(
        series,
        efectivo,
        decisor,
        base,
        costo,
        fechas,
        reglas_publicacion=reglas_publicacion,
        feriados=feriados,
    )


def correr_desde_datos(
    series,
    efectivo,
    perfil,
    *,
    reglas_publicacion=None,
    feriados=frozenset(),
    huellas_previas: set[str] | None = None,
    incluir_ampliadas: bool = False,
    contexto_ampliado: dict[str, Any] | None = None,
):
    base = pesos_base(perfil)
    reglas = perfil["backtest"]
    if not base:
        return {
            "estrategias": [],
            "meses": 0,
            "desde": None,
            "nota": "Tu perfil no tiene acciones ni oro: no hay reglas que probar.",
            "pruebas_registro": [],
        }
    faltan = [t for t in base if t not in series]
    if faltan or "SPY" not in series:
        return {
            "estrategias": [],
            "meses": 0,
            "desde": None,
            "nota": f"Faltan series: {', '.join(faltan)}",
            "pruebas_registro": [],
        }
    claves_activas = tuple(ESTRATEGIAS.keys()) if incluir_ampliadas else _CLAVES_CLASICAS
    claves_reglas = _REGLAS_AMPLIADAS if incluir_ampliadas else _REGLAS_CLASICAS
    inicio = max(series[t][0][0] for t in base)
    fechas = [d for d in fines_de_mes(series["SPY"]) if (d - inicio).days > 300]
    if len(fechas) < 2:
        return {
            "estrategias": [],
            "meses": 0,
            "desde": None,
            "nota": "No alcanza el historial para correr la prueba histórica.",
            "pruebas_registro": [],
        }
    corridas = {
        clave: _correr_carry_o_valor(
            clave,
            ESTRATEGIAS[clave][2],
            series,
            efectivo,
            base,
            reglas["costo_por_operacion_pct"] / 100,
            fechas,
            perfil,
            contexto_ampliado,
            reglas_publicacion,
            feriados,
        )
        for clave in claves_activas
    }
    referencia = corridas["estrategica_fija"]
    caida_referencia = resumen(referencia, efectivo)["caida"]

    huellas_reglas = {c: huella_json(_parametros_regla(c, perfil)) for c in claves_reglas}
    todas_huellas = set(huellas_previas or ()) | set(huellas_reglas.values())
    total_distintas = max(1, len(todas_huellas))

    datos_por_clave = {clave: resumen(corridas[clave], efectivo) for clave in claves_activas}
    p_brutos: dict[str, float] = {}
    excesos_por_regla: dict[str, list[float]] = {}
    for clave in claves_reglas:
        excesos = [r - ref for (_, r), (_, ref) in zip(corridas[clave], referencia)]
        excesos_por_regla[clave] = excesos
        p_brutos[clave] = p_valor_bootstrap_estacionario(excesos, bloque_medio=6.0, remuestreos=5000, semilla=7)

    holm_lista = ajuste_holm([p_brutos[c] for c in claves_reglas], total_pruebas=total_distintas)
    p_holm_mapa = dict(zip(claves_reglas, holm_lista))

    salida = []
    registros: list[dict[str, Any]] = []
    for clave in claves_activas:
        nombre, descripcion, _ = ESTRATEGIAS[clave]
        datos = datos_por_clave[clave]
        ganadas = ventanas_ganadas(corridas[clave], referencia, reglas["ventana_meses"])
        es_regla = clave in claves_reglas
        criterio: dict[str, Any] | None = None
        aprobada = False
        if es_regla:
            excesos = excesos_por_regla[clave]
            mitad = len(excesos) // 2
            ex_1 = float(np.mean(excesos[:mitad])) if mitad > 0 else 0.0
            ex_2 = float(np.mean(excesos[mitad:])) if len(excesos) - mitad > 0 else 0.0
            cond_ventanas = bool(ganadas is not None and ganadas * 100 >= reglas["minimo_ventanas_ganadas_pct"])
            cond_confianza = p_holm_mapa[clave] <= 0.05
            cond_riesgo = datos["caida"] >= caida_referencia - 0.05
            cond_estabilidad = ex_1 > 0.0 and ex_2 > 0.0
            aprobada = cond_ventanas and cond_confianza and cond_riesgo and cond_estabilidad
            params = _parametros_regla(clave, perfil)
            criterio = {
                "regla": clave,
                "parametros_json": json.dumps(params, sort_keys=True, ensure_ascii=False),
                "huella_regla": huellas_reglas[clave],
                "ventanas_ganadas_pct": None if ganadas is None else round(ganadas * 100, 4),
                "cond_ventanas": cond_ventanas,
                "p_valor": round(p_brutos[clave], 8),
                "p_valor_holm": round(p_holm_mapa[clave], 8),
                "cond_confianza": cond_confianza,
                "caida_regla_pct": round(datos["caida"] * 100, 4),
                "caida_referencia_pct": round(caida_referencia * 100, 4),
                "cond_riesgo": cond_riesgo,
                "exceso_primera_mitad": round(ex_1, 8),
                "exceso_segunda_mitad": round(ex_2, 8),
                "cond_estabilidad": cond_estabilidad,
                "aprueba": aprobada,
                "semilla": 7,
                "version_motor": "3.0",
            }
            registros.append(criterio)

        estado = ("aprobada" if aprobada else "desactivada") if es_regla else "referencia"
        salida.append(
            {
                "clave": clave,
                "nombre": nombre,
                "descripcion": descripcion,
                "estado": estado,
                "ventanas_ganadas": ganadas if es_regla or clave in ("sp500", "reparto_igual") else None,
                "ultimos_3": resumen(corridas[clave][-36:], efectivo)["cagr"],
                "criterio": criterio,
                **datos,
            }
        )
    return {
        "estrategias": salida,
        "meses": len(referencia),
        "desde": fechas[0].isoformat(),
        "nota": "",
        "total_reglas_evaluadas": total_distintas,
        "pruebas_registro": registros,
    }


def aprobadas(resultado):
    return {e["clave"] for e in resultado["estrategias"] if e["estado"] == "aprobada"}
