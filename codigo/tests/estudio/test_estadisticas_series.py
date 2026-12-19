"""G18: medidas de una serie (variaciones, percentil, tendencia, quiebre) con casos calculados a mano."""

from __future__ import annotations

from datetime import date, timedelta

from inversor.dominio.estudio.estadisticas import (
    estadisticas,
    percentil,
    tendencia_y_aceleracion,
)

HOY = date(2026, 12, 18)


def _diaria(valor_inicial: float, paso: float, dias: int, hasta: date = HOY):
    return [(hasta - timedelta(days=dias - 1 - i), valor_inicial + paso * i) for i in range(dias)]


def test_variaciones_de_un_nivel_son_porcentuales():
    serie = [(HOY - timedelta(days=365), 100.0), (HOY - timedelta(days=30), 120.0), (HOY, 126.0)]
    e = estadisticas(serie, tipo="nivel")
    assert e["valor"] == 126.0 and e["fecha"] == HOY
    assert round(e["mes"], 4) == 5.0  # 126 / 120 - 1
    assert round(e["anual"], 4) == 26.0


def test_variaciones_de_una_tasa_son_en_puntos():
    serie = [(HOY - timedelta(days=365), 40.0), (HOY - timedelta(days=30), 30.0), (HOY, 28.0)]
    e = estadisticas(serie, tipo="tasa")
    assert round(e["mes"], 4) == -2.0 and round(e["anual"], 4) == -12.0


def test_un_flujo_porcentual_compone_en_vez_de_comparar():
    # inflación mensual de 2 % durante 12 meses: anual = 1,02**12 - 1
    serie = [(date(2025 + (m > 12), (m - 1) % 12 + 1, 1), 2.0) for m in range(1, 13)]
    serie = sorted(serie)
    e = estadisticas(serie, tipo="flujo_pct")
    assert round(e["anual"], 3) == round((1.02**12 - 1) * 100, 3)
    assert round(e["tri_anualizada"], 3) == round((1.02**12 - 1) * 100, 3)  # tres meses de 2 %, llevados al año


def test_sin_historia_suficiente_no_inventa():
    e = estadisticas([(HOY, 10.0)], tipo="nivel")
    assert e["valor"] == 10.0
    assert e["mes"] is None and e["anual"] is None and e["percentil_5a"] is None and e["z_1a"] is None
    assert estadisticas([], tipo="nivel")["valor"] is None


def test_percentil_con_historia_que_alcanza():
    serie = _diaria(1.0, 1.0, 2000)  # sube siempre: el último es el máximo
    assert percentil(serie, anios=5) == 100.0
    assert percentil(_diaria(1.0, 1.0, 400), anios=5) is None  # no alcanza para 5 años


def test_tendencia_sube_baja_plana():
    sube = _diaria(100.0, 1.0, 400)
    assert tendencia_y_aceleracion(sube)[0] == "sube"
    baja = _diaria(500.0, -1.0, 400)
    assert tendencia_y_aceleracion(baja)[0] == "baja"
    plana = [(f, 100.0 + (0.01 if i % 2 else 0)) for i, (f, _) in enumerate(_diaria(0, 0, 400))]
    assert tendencia_y_aceleracion(plana)[0] == "plana"


def test_aceleracion_detecta_pendiente_mayor():
    base = _diaria(0.0, 1.0, 230)
    ultimo = base[-1][1]
    acelera = base + [(HOY - timedelta(days=179 - i), ultimo + 4.0 * (i + 1)) for i in range(180)]
    acelera = [(f, v) for f, v in acelera if f <= HOY]
    assert tendencia_y_aceleracion(sorted(acelera))[1] is True


def test_quiebre_marca_un_salto_fuera_de_tres_desvios():
    base = [(HOY - timedelta(days=60 - i), 100.0 + (i % 3) * 0.1) for i in range(60)]
    con_salto = [*base[:-1], (HOY, 140.0)]
    assert estadisticas(con_salto, tipo="nivel")["quiebre"] is True
    assert estadisticas(base, tipo="nivel")["quiebre"] is False
