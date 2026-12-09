"""Las 6 propiedades obligatorias de 13 §6 sobre comisiones y costos netos."""

from __future__ import annotations

import copy
from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st
from inversor.config.carga import config
from inversor.dominio.costos import (
    broker_mas_barato,
    costo_operacion,
    costos_grupos_para_planes,
    rendimiento_neto,
)


def _catalogo_sintetico(
    *,
    comision_pct: float | None = 0.6,
    minimo_ars: float | None = 0.0,
    derechos_pct: float | None = 0.0,
    incluye_derechos: bool | None = True,
    incluye_iva: bool | None = True,
    comision_b2_pct: float | None = 0.3,
    minimo_b2_ars: float | None = 0.0,
) -> dict:
    return {
        "version_config": 1,
        "mercado": {
            "derechos": {
                "acciones_ar": {"pct": derechos_pct, "fuente": "byma_tarifas"},
                "cedear": {"pct": derechos_pct, "fuente": "byma_tarifas"},
                "bonos": {"pct": derechos_pct, "fuente": "byma_tarifas"},
                "letras": {"pct": derechos_pct, "fuente": "byma_tarifas"},
            },
            "iva_pct": {"valor": 21, "fuente": "ley_iva"},
            "iva_sobre_derechos": {"valor": True, "fuente": "byma_tarifas"},
        },
        "brokers": {
            "cocos": {
                "nombre": "Cocos Capital",
                "sitio": "https://ejemplo.local/cocos",
                "fuente": "tarifario_test",
                "planes": {
                    "estandar": {
                        "acciones_ar": {
                            "comision_pct": comision_pct,
                            "minimo_ars": minimo_ars,
                            "incluye_derechos": incluye_derechos,
                            "incluye_iva": incluye_iva,
                        },
                        "cedear": {
                            "comision_pct": comision_pct,
                            "minimo_ars": minimo_ars,
                            "incluye_derechos": incluye_derechos,
                            "incluye_iva": incluye_iva,
                        },
                        "bonos": {
                            "comision_pct": comision_pct,
                            "minimo_ars": minimo_ars,
                            "incluye_derechos": incluye_derechos,
                            "incluye_iva": incluye_iva,
                        },
                        "letras": {
                            "comision_pct": comision_pct,
                            "minimo_ars": minimo_ars,
                            "incluye_derechos": incluye_derechos,
                            "incluye_iva": incluye_iva,
                        },
                        "fci": {"suscripcion_pct": 0.0, "rescate_pct": 0.0},
                        "caucion": {"comision_pct_anual": 0.0, "minimo_ars": 0.0},
                        "dolar_mep": {
                            "comision_pct": comision_pct,
                            "minimo_ars": minimo_ars,
                            "incluye_derechos": incluye_derechos,
                            "incluye_iva": incluye_iva,
                        },
                        "custodia": {"pct_anual": 0.0, "minimo_mensual_ars": 0.0},
                    }
                },
            },
            "balanz": {
                "nombre": "Balanz",
                "sitio": "https://ejemplo.local/balanz",
                "fuente": "tarifario_test",
                "planes": {
                    "estandar": {
                        "cedear": {
                            "comision_pct": comision_b2_pct,
                            "minimo_ars": minimo_b2_ars,
                            "incluye_derechos": True,
                            "incluye_iva": True,
                        },
                        "bonos": {
                            "comision_pct": comision_b2_pct,
                            "minimo_ars": minimo_b2_ars,
                            "incluye_derechos": True,
                            "incluye_iva": True,
                        },
                        "acciones_ar": {
                            "comision_pct": comision_b2_pct,
                            "minimo_ars": minimo_b2_ars,
                            "incluye_derechos": True,
                            "incluye_iva": True,
                        },
                        "letras": {
                            "comision_pct": comision_b2_pct,
                            "minimo_ars": minimo_b2_ars,
                            "incluye_derechos": True,
                            "incluye_iva": True,
                        },
                        "fci": {"suscripcion_pct": 0.0, "rescate_pct": 0.0},
                        "caucion": {"comision_pct_anual": 0.0, "minimo_ars": 0.0},
                        "dolar_mep": {
                            "comision_pct": comision_b2_pct,
                            "minimo_ars": minimo_b2_ars,
                            "incluye_derechos": True,
                            "incluye_iva": True,
                        },
                        "custodia": {"pct_anual": 0.0, "minimo_mensual_ars": 0.0},
                    }
                },
            },
        },
        "fuentes": {
            "byma_tarifas": {"titulo": "BYMA", "url": "https://byma.com.ar", "consultado": "2026-12-08"},
            "ley_iva": {"titulo": "Ley IVA", "url": "https://servicios.infoleg.gob.ar", "consultado": "2026-12-08"},
            "tarifario_test": {"titulo": "Test", "url": "https://ejemplo.local", "consultado": "2026-12-08"},
        },
    }


@given(
    monto=st.decimals(min_value=Decimal("100"), max_value=Decimal("10000000"), places=2),
    bruto=st.floats(min_value=-0.5, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_propiedad_1_costos_en_cero_igual_a_bruto(monto, bruto):
    cat = _catalogo_sintetico(
        comision_pct=0.0, minimo_ars=0.0, derechos_pct=0.0, incluye_derechos=True, incluye_iva=True
    )
    d = costo_operacion(monto, "cocos", "estandar", "cedear", "compra", cat)
    assert d.total_ars == Decimal("0")
    assert d.total_fraccion == Decimal("0")
    res = rendimiento_neto(bruto, d.total_fraccion)
    assert abs(res["neto"] - bruto) <= 1e-12


def test_propiedad_2_catalogo_generico_reproduce_costos_planes():
    cat = _catalogo_sintetico(
        comision_pct=0.6, minimo_ars=0.0, derechos_pct=0.0, incluye_derechos=True, incluye_iva=True
    )
    perfil_brokers = {"seleccionados": ["cocos"], "principal": "cocos", "planes": {"cocos": "estandar"}}
    grupos, avisos = costos_grupos_para_planes(cat, perfil_brokers, Decimal("100000"), respaldo_por_operacion_pct=0.6)
    assert abs(grupos["cedear"] - 0.012) <= 1e-9
    assert abs(grupos["bonos_usd"] - 0.012) <= 1e-9
    assert abs(grupos["pesos"] - 0.012) <= 1e-9
    assert abs(grupos["acciones_ar"] - 0.012) <= 1e-9
    assert avisos == []


@given(
    monto=st.decimals(min_value=Decimal("100"), max_value=Decimal("10000000"), places=2),
    pct=st.floats(min_value=0.0, max_value=5.0, allow_nan=False, allow_infinity=False),
    minimo=st.decimals(min_value=Decimal("0"), max_value=Decimal("5000"), places=2),
    bruto=st.floats(min_value=-0.5, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_propiedad_3_neto_menor_igual_bruto_sin_negativos(monto, pct, minimo, bruto):
    cat = _catalogo_sintetico(comision_pct=pct, minimo_ars=float(minimo))
    d = costo_operacion(monto, "cocos", "estandar", "cedear", "compra", cat)
    assert d.total_ars is not None and d.total_ars >= 0
    assert d.total_fraccion is not None and d.total_fraccion >= 0
    res = rendimiento_neto(bruto, d.total_fraccion)
    assert res["neto"] <= bruto + 1e-12


@given(
    m1=st.decimals(min_value=Decimal("500"), max_value=Decimal("500000"), places=2),
    delta=st.decimals(min_value=Decimal("100"), max_value=Decimal("500000"), places=2),
    minimo=st.decimals(min_value=Decimal("0"), max_value=Decimal("2000"), places=2),
)
def test_propiedad_4_costo_porcentual_no_sube_cuando_sube_el_monto(m1, delta, minimo):
    m2 = m1 + delta
    cat = _catalogo_sintetico(comision_pct=0.5, minimo_ars=float(minimo), incluye_derechos=False, derechos_pct=0.08)
    d1 = costo_operacion(m1, "cocos", "estandar", "cedear", "compra", cat)
    d2 = costo_operacion(m2, "cocos", "estandar", "cedear", "compra", cat)
    assert d1.total_fraccion is not None and d2.total_fraccion is not None
    # Tolerancia acotada por el redondeo a centavos de ARS de cada componente sobre m1
    assert d2.total_fraccion <= d1.total_fraccion + Decimal("0.02") / m1


@given(
    monto=st.decimals(min_value=Decimal("1000"), max_value=Decimal("5000000"), places=2),
    c1=st.floats(min_value=0.0, max_value=2.0, allow_nan=False, allow_infinity=False),
    c2=st.floats(min_value=0.0, max_value=2.0, allow_nan=False, allow_infinity=False),
)
def test_propiedad_5_broker_sugerido_nunca_es_mas_caro_que_principal(monto, c1, c2):
    cat = _catalogo_sintetico(comision_pct=c1, comision_b2_pct=c2)
    principal = costo_operacion(monto, "cocos", "estandar", "cedear", "compra", cat)
    mejor_id, mejor_d = broker_mas_barato(
        monto, ["cocos", "balanz"], {"cocos": "estandar", "balanz": "estandar"}, "cedear", "compra", cat
    )
    assert mejor_id in ("cocos", "balanz")
    assert mejor_d is not None and mejor_d.total_ars <= principal.total_ars


@given(bruto=st.floats(min_value=-0.5, max_value=1.0, allow_nan=False, allow_infinity=False))
def test_propiedad_6_sd_nunca_produce_neto_numerico(bruto):
    cat = copy.deepcopy(config("comisiones")) if False else _catalogo_sintetico(comision_pct=None)
    d = costo_operacion(Decimal("50000"), "cocos", "estandar", "cedear", "compra", cat)
    assert d.total_ars is None
    assert d.total_fraccion is None
    assert d.motivo_sd
    res = rendimiento_neto(bruto, d.total_fraccion)
    assert res["neto"] is None
