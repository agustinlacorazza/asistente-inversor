"""Pruebas del seguimiento de señales, puro y sin mirar el futuro (`15/04` §5, `15/05` §5.5)."""

from __future__ import annotations

from datetime import date, timedelta

from hypothesis import given
from hypothesis import strategies as st
from inversor.dominio.observatorio.seguimiento import (
    evaluar_senal,
    serie_real_de_clave_tesis,
    tablero_aciertos,
    version_metodo,
)

K = {"leve": 0.5, "moderada": 1, "fuerte": 2}
REGLAS = {"riesgo_pais": {"tipo": "habiles", "dias": 1}}


def _serie_tendencia(desde: date, hasta: date, inicio_valor: float, paso: float) -> list[tuple[date, float]]:
    """Serie diaria (fines de semana incluidos para simplificar) con tendencia lineal leve + ruido nulo."""
    puntos = []
    valor = inicio_valor
    d = desde
    while d <= hasta:
        puntos.append((d, valor))
        valor += paso
        d += timedelta(days=1)
    return puntos


def test_serie_real_de_clave_tesis_resuelve_prefijos():
    assert serie_real_de_clave_tesis("ar.riesgo") == ("riesgo_pais", "dif")
    assert serie_real_de_clave_tesis("mundo.t10") == ("px:^TNX", "dif")
    assert serie_real_de_clave_tesis("ar.ccl") == ("dolar:ccl", "rel")
    assert serie_real_de_clave_tesis("ar.inexistente") is None


def test_senal_cumplida_dif_sube():
    fecha_tesis = date(2026, 1, 15)
    # Serie con salto fuerte y sostenido después de fecha_tesis.
    puntos = _serie_tendencia(date(2023, 1, 1), date(2026, 1, 1), 500, 0.01)
    puntos.append((date(2026, 2, 5), 900.0))  # fin: salto grande, con margen de rezago antes de fecha_fin
    res = evaluar_senal(
        serie="riesgo_pais",
        tipo="dif",
        condicion="sube",
        magnitud="leve",
        puntos=sorted(puntos),
        regla_publicacion=REGLAS,
        feriados=frozenset(),
        fecha_tesis=fecha_tesis,
        plazo_dias=30,
        meses_sigma=36,
        ventanas_minimas=24,
        k=K,
    )
    assert res["resultado"] == "cumplida"
    assert res["cambio"] > 0
    assert res["ventanas"] >= 24


def test_senal_no_cumplida_cuando_no_se_mueve():
    fecha_tesis = date(2026, 1, 15)
    puntos = _serie_tendencia(date(2023, 1, 1), date(2026, 3, 1), 500, 0.0)
    res = evaluar_senal(
        serie="riesgo_pais",
        tipo="dif",
        condicion="sube",
        magnitud="leve",
        puntos=sorted(puntos),
        regla_publicacion=REGLAS,
        feriados=frozenset(),
        fecha_tesis=fecha_tesis,
        plazo_dias=30,
        meses_sigma=36,
        ventanas_minimas=24,
        k=K,
    )
    assert res["resultado"] in ("no_cumplida", "sin_datos")


def test_pocas_ventanas_da_sin_datos():
    fecha_tesis = date(2026, 1, 15)
    puntos = _serie_tendencia(date(2025, 12, 1), date(2026, 3, 1), 500, 1.0)
    res = evaluar_senal(
        serie="riesgo_pais",
        tipo="dif",
        condicion="sube",
        magnitud="leve",
        puntos=sorted(puntos),
        regla_publicacion=REGLAS,
        feriados=frozenset(),
        fecha_tesis=fecha_tesis,
        plazo_dias=30,
        meses_sigma=36,
        ventanas_minimas=24,
        k=K,
    )
    assert res["resultado"] == "sin_datos"
    assert res["ventanas"] < 24


def test_serie_trampa_no_altera_sigma_ni_inicio():
    """Un valor posterior a `fecha_tesis` cambiado a propósito no cambia σ ni `inicio` (S-45)."""
    fecha_tesis = date(2026, 1, 15)
    puntos_normales = sorted(_serie_tendencia(date(2023, 1, 1), date(2026, 2, 20), 500, 0.01))

    base = dict(
        serie="riesgo_pais",
        tipo="dif",
        condicion="sube",
        magnitud="leve",
        regla_publicacion=REGLAS,
        feriados=frozenset(),
        fecha_tesis=fecha_tesis,
        plazo_dias=30,
        meses_sigma=36,
        ventanas_minimas=24,
        k=K,
    )
    res_normal = evaluar_senal(puntos=puntos_normales, **base)

    puntos_trampa = [
        (d, v if d <= fecha_tesis else v + 100000.0)  # un valor absurdo solo visible mirando el futuro
        for d, v in puntos_normales
    ]
    res_trampa = evaluar_senal(puntos=puntos_trampa, **base)

    assert res_trampa["valor_inicio"] == res_normal["valor_inicio"]
    assert res_trampa["sigma"] == res_normal["sigma"]
    assert res_trampa["ventanas"] == res_normal["ventanas"]


@given(valor_futuro=st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False))
def test_propiedad_agregar_dato_futuro_no_cambia_el_resultado(valor_futuro: float):
    """Un dato fechado después de lo que la decisión puede conocer no cambia nada (`15/05` S-45)."""
    fecha_tesis = date(2026, 1, 15)
    puntos = sorted(_serie_tendencia(date(2023, 1, 1), date(2026, 3, 1), 500, 0.02))
    base = dict(
        serie="riesgo_pais",
        tipo="dif",
        condicion="sube",
        magnitud="leve",
        regla_publicacion=REGLAS,
        feriados=frozenset(),
        fecha_tesis=fecha_tesis,
        plazo_dias=30,
        meses_sigma=36,
        ventanas_minimas=24,
        k=K,
    )
    res_base = evaluar_senal(puntos=puntos, **base)
    puntos_con_futuro = sorted([*puntos, (date(2026, 4, 1), valor_futuro)])
    res_con_futuro = evaluar_senal(puntos=puntos_con_futuro, **base)
    assert res_con_futuro == res_base


def test_version_metodo_es_determinista_y_sensible_a_cambios():
    cfg = {"meses_sigma": 36, "ventanas_minimas": 24, "k": {"leve": "0.5"}, "observaciones_minimas": 20}
    v1 = version_metodo(cfg)
    v2 = version_metodo(cfg)
    assert v1 == v2
    cfg2 = {**cfg, "ventanas_minimas": 30}
    assert version_metodo(cfg2) != v1


def test_tablero_aciertos_pocas_observaciones():
    evaluaciones = [{"resultado": "cumplida", "escenario": "base"} for _ in range(5)]
    res = tablero_aciertos(evaluaciones, observaciones_minimas=20)
    assert res["pocas_observaciones"] is True
    assert res["total_evaluadas"] == 5


def test_tablero_aciertos_con_suficientes_observaciones_y_escenario_mas_parecido():
    evaluaciones = (
        [{"resultado": "cumplida", "escenario": "base"} for _ in range(15)]
        + [{"resultado": "no_cumplida", "escenario": "base"} for _ in range(3)]
        + [{"resultado": "cumplida", "escenario": "favorable"} for _ in range(1)]
        + [{"resultado": "no_cumplida", "escenario": "favorable"} for _ in range(1)]
        + [{"resultado": "sin_datos", "escenario": "adverso"} for _ in range(2)]
    )
    res = tablero_aciertos(evaluaciones, observaciones_minimas=20)
    assert res["pocas_observaciones"] is False
    assert res["total_evaluadas"] == len(evaluaciones)
    assert res["escenario_mas_parecido"] == "base"
    assert "adverso" not in res["por_escenario"]  # solo 2 evaluadas (sin_datos no cuenta), queda afuera


def test_tablero_aciertos_empate_no_puede_decir():
    evaluaciones = (
        [{"resultado": "cumplida", "escenario": "base"} for _ in range(2)]
        + [{"resultado": "cumplida", "escenario": "favorable"} for _ in range(2)]
        + [{"resultado": "no_cumplida", "escenario": "x"} for _ in range(16)]
    )
    res = tablero_aciertos(evaluaciones, observaciones_minimas=20)
    assert res["escenario_mas_parecido"] is None
