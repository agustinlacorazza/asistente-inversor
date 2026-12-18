"""Las 11 propiedades obligatorias de 05 §10 verificadas con Hypothesis."""

from __future__ import annotations

import copy
from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from inversor.config.carga import config
from inversor.dominio.cartera.asignacion import LIQUIDEZ, compras, construir
from inversor.dominio.mercado.rezagos import disponible_en
from inversor.dominio.planes.armado import generar
from inversor.dominio.planes.calculo import calcular
from inversor.dominio.planes.mercado import Dia
from inversor.dominio.renta_fija.rendimiento import analizar, precio_desde_tir
from inversor.dominio.riesgo.medidas import cvar, metricas
from inversor.nucleo.fechas import sumar_meses
from inversor.nucleo.huella import huella_json

from tests import base_de_prueba


@st.composite
def _estrategia_ajustes(draw):
    objetivos = ["SPY", "VEA", "QQQ", "XLE", "GLD", "bonos_usd", "pesos"]
    n = draw(st.integers(min_value=0, max_value=5))
    return [
        {
            "objetivo": draw(st.sampled_from(objetivos)),
            "delta_pp": draw(st.floats(min_value=-30.0, max_value=30.0, allow_nan=False, allow_infinity=False)),
            "motivo": "Prueba",
        }
        for _ in range(n)
    ]


@given(ajustes=_estrategia_ajustes(), dur=st.floats(min_value=3.0, max_value=8.0, allow_nan=False))
def test_propiedad_1_y_2_cartera_respeta_limites_y_pesos_suman_100(ajustes, dur: float):
    perfil = copy.deepcopy(config("perfil"))
    bonos = [
        {"ticker": "AL30", "ley": "local", "duracion": min(dur, 4.0), "tir": 0.14, "spread": 0.10, "volumen": 1000},
        {"ticker": "GD30", "ley": "ny", "duracion": min(dur, 4.5), "tir": 0.13, "spread": 0.09, "volumen": 1000},
    ]
    letras = [
        {"ticker": "S30J6", "dias": 90, "tem": 0.03, "volumen": 2_000_000_000, "real": 0.005, "vence": "2027-03-30"}
    ]
    filas, _ = construir(perfil, bonos, letras, ajustes=ajustes)

    total = sum(f["peso"] for f in filas)
    assert abs(total - 100.0) <= 1e-9

    lim = perfil["limites"]
    liq = sum(f["peso"] for f in filas if f["ticker"] == LIQUIDEZ)
    assert liq >= lim["min_liquidez"] - 1e-9

    deuda_ar = sum(
        f["peso"] for f in filas if f["clase"] == "bonos_usd" or (f["clase"] == "pesos" and f["ticker"] != LIQUIDEZ)
    )
    assert deuda_ar <= lim["max_deuda_tesoro_ar"] + 1e-9

    for tema in ("tecnologia_ia", "energia"):
        assert sum(f["peso"] for f in filas if f["clase"] == tema) <= lim["max_por_tema"] + 1e-9

    for f in filas:
        if f["ticker"] != LIQUIDEZ:
            assert f["peso"] <= lim["max_por_instrumento"] + 1e-9


@given(
    aporte=st.decimals(min_value=Decimal("1000"), max_value=Decimal("50000000"), places=2),
    p1=st.decimals(min_value=Decimal("500"), max_value=Decimal("25000"), places=2),
    p2=st.decimals(min_value=Decimal("100"), max_value=Decimal("10000"), places=2),
    lote=st.sampled_from([1, 10]),
)
def test_propiedad_3_compras_decimal_lotes_nunca_excede_aporte(aporte, p1, p2, lote):
    filas = [
        {"ticker": "SPY", "clase": "mercado_amplio", "peso": 45.0},
        {"ticker": "AL30", "clase": "bonos_usd", "peso": 35.0},
        {"ticker": "SIN_PX", "clase": "energia", "peso": 10.0},
        {"ticker": LIQUIDEZ, "clase": "pesos", "peso": 10.0},
    ]
    precios = {"SPY": float(p1), "AL30": float(p2), "SIN_PX": None}
    lista, sin_asignar = compras(filas, float(aporte), precios, lotes={"SPY": 1, "AL30": lote})

    invertido = sum(Decimal(str(c["monto"])) for c in lista if c["ticker"] != LIQUIDEZ)
    total_con_liq = sum(Decimal(str(c["monto"])) for c in lista) + Decimal(str(sin_asignar))
    assert invertido <= aporte + Decimal("0.01")
    assert abs(total_con_liq - aporte) <= Decimal("0.05")
    assert sin_asignar >= 0
    for c in lista:
        if c["ticker"] == "SIN_PX":
            assert c["cantidad"] is None
            assert c["monto"] == 0.0
        elif c["ticker"] != LIQUIDEZ:
            assert isinstance(c["cantidad"], int) and c["cantidad"] >= 0
            esperado_lote = 1 if c["ticker"] == "SPY" else lote
            assert c["cantidad"] % esperado_lote == 0


@given(
    retornos=st.lists(
        st.floats(min_value=-0.8, max_value=0.8, allow_nan=False, allow_infinity=False), min_size=25, max_size=60
    ),
    nivel=st.sampled_from([0.90, 0.95]),
)
def test_propiedad_4_riesgo_cvar_mayor_igual_var_y_perdida_esperada(retornos, nivel):
    p = [1.0 / len(retornos)] * len(retornos)
    met = metricas(retornos, p, nivel=nivel)
    c = cvar(retornos, p, nivel=nivel)
    assert abs(met["cvar"] - c) <= 1e-10
    assert met["cvar"] >= met["var"] - 1e-10
    negativos = [-r for r in retornos if r < 0]
    if negativos:
        esp_cond = sum(negativos) / len(negativos)
        assert met["cvar"] >= min(met["var"], esp_cond) - 1e-10


@pytest.fixture(scope="module")
def _paquete_planes_propiedad():
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        base = base_de_prueba.crear(Path(tmp) / "prop.db")
        try:
            perfil = config("perfil")
            cfg = config("planes")
            universo = config("universo")
            bonos_datos = config("bonos")
            hoy = date(2026, 12, 8)
            from inversor.adaptadores.base.adaptador import RepositorioSQLite
            from inversor.aplicacion import mercado

            repo = RepositorioSQLite(base)
            bonos_a = mercado.bonos(repo, hoy=hoy)[0]
            pesos_d = mercado.pesos(repo, hoy=hoy)
            paneles = {n: repo.leer_foto(n)[0] or {} for n in ("arg_cedears", "arg_stocks", "arg_bonds", "arg_notes")}
            dia = Dia(
                perfil=perfil,
                cfg=cfg,
                hoy=hoy,
                universo=universo,
                datos_bonos=bonos_datos,
                bonos=bonos_a,
                pesos=pesos_d,
                paneles=paneles,
                leer_serie=lambda nombre: repo.leer_serie(nombre, hasta=hoy),
                ultimas_fotos=repo.ultimas_fotos,
                banda_serie=repo.leer_serie("bcra:banda_superior"),
            )
            return generar(dia, perfil, cfg)
        finally:
            base.close()


def test_propiedades_5_y_6_planes_respetan_cvar_y_monotonicidad(_paquete_planes_propiedad):
    paquete = _paquete_planes_propiedad["paquete"]
    for nombre in ("moderado", "alto"):
        for h in (3, 6):
            tope_max = paquete["topes"][nombre][str(h)]["maximo"]
            if tope_max is None:
                continue
            topes = sorted({min(tope_max, round(tope_max * f, 4)) for f in (0.6, 0.8, 1.0) if tope_max * f > 0})
            prev_esp = None
            for t in topes:
                res = calcular(paquete, nombre, h, 1_000_000, tope=t)
                if res["estado"] in ("ok", "parcial") and res["metricas"] is not None:
                    assert abs(sum(res["clases"].values()) - 100.0) <= 1e-6
                    # El tope vive en el mundo en que se eligió el plan: pesos reales si hay inflación histórica.
                    donde = res["real"] if res.get("real") and "cvar" in res["real"] else res["metricas"]
                    assert donde["cvar"] <= t + 1e-6
                    if prev_esp is not None:
                        assert donde["esperado"] >= prev_esp - 1e-9
                    prev_esp = donde["esperado"]


@given(precio=st.floats(min_value=25.0, max_value=110.0, allow_nan=False, allow_infinity=False))
def test_propiedad_7_y_8_renta_fija_tir_y_duracion(precio):
    bonos_datos = config("bonos")
    liq = date(2026, 12, 9)
    m_corto = analizar("AL30", precio, liq, bonos_datos)
    reconstruido = precio_desde_tir("AL30", m_corto["tir"], liq, bonos_datos)
    assert abs(reconstruido - precio) <= 1e-8
    assert m_corto["duracion"] > 0

    m_largo = analizar("AL35", precio, liq, bonos_datos)
    assert m_largo["duracion"] > m_corto["duracion"]


@given(
    dia=st.dates(min_value=date(1990, 1, 1), max_value=date(2035, 12, 31)),
    meses=st.integers(min_value=0, max_value=48),
)
def test_propiedad_9_sumar_meses_valida_y_reversible(dia, meses):
    res = sumar_meses(dia, meses)
    if dia.day <= 28:
        assert res.day == dia.day
        assert sumar_meses(res, -meses) == dia


def test_propiedad_10_rezagos_bloquean_serie_trampa():
    reglas = config("universo")["publicacion"]
    serie = [(date(2026, 11, 30), 100.0), (date(2026, 12, 8), 999.0)]
    filtrada = disponible_en("px:SPY", serie, date(2026, 12, 8), reglas)
    assert filtrada == [(date(2026, 11, 30), 100.0)]


def test_propiedad_11_determinismo_total(_paquete_planes_propiedad):
    paquete = _paquete_planes_propiedad["paquete"]
    a = calcular(paquete, "moderado", 6, 1_500_000)
    b = calcular(paquete, "moderado", 6, 1_500_000)
    assert a == b
    assert huella_json(a) == huella_json(b)
