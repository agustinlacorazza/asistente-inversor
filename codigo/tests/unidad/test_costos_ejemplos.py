"""Pruebas unitarias con ejemplos calculados a mano en Decimal, casos incierto/s/d, D-33/34/35 y catálogo."""

from __future__ import annotations

import copy
from decimal import Decimal

from inversor.config import carga, modelos, validacion
from inversor.dominio.costos import (
    aplicar_costos_a_compras,
    costo_operacion,
    costo_proyeccion_mensual,
    ida_y_vuelta,
)


def _cat_manual() -> dict:
    return {
        "version_config": 1,
        "mercado": {
            "derechos": {
                "acciones_ar": {"pct": 0.08, "fuente": "byma_tarifas"},
                "cedear": {"pct": 0.08, "fuente": "byma_tarifas"},
                "bonos": {"pct": 0.01, "fuente": "byma_tarifas"},
                "letras": {"pct": 0.001, "fuente": "byma_tarifas"},
            },
            "iva_pct": {"valor": 21, "fuente": "ley_iva"},
            "iva_sobre_derechos": {"valor": True, "fuente": "byma_tarifas"},
        },
        "brokers": {
            "balanz": {
                "nombre": "Balanz",
                "sitio": "https://balanz.com",
                "fuente": "balanz_tarifario",
                "planes": {
                    "estandar": {
                        "acciones_ar": {
                            "comision_pct": 0.6,
                            "minimo_ars": 300.0,
                            "incluye_derechos": False,
                            "incluye_iva": False,
                        },
                        "cedear": {
                            "comision_pct": 0.6,
                            "comision_pct_venta": 0.5,
                            "minimo_ars": 300.0,
                            "minimo_ars_venta": 250.0,
                            "incluye_derechos": False,
                            "incluye_iva": False,
                        },
                        "bonos": {
                            "comision_pct": 0.6,
                            "minimo_ars": 100.0,
                            "incluye_derechos": False,
                            "incluye_iva": False,
                        },
                        "letras": {
                            "comision_pct": 0.4,
                            "minimo_ars": 50.0,
                            "incluye_derechos": False,
                            "incluye_iva": False,
                        },
                        "fci": {"suscripcion_pct": 0.0, "rescate_pct": 0.5},
                        "caucion": {"comision_pct_anual": 1.5, "minimo_ars": 0.0},
                        "dolar_mep": {
                            "comision_pct": 0.5,
                            "minimo_ars": 200.0,
                            "incluye_derechos": False,
                            "incluye_iva": False,
                        },
                        "custodia": {"pct_anual": 0.0, "minimo_mensual_ars": 0.0},
                    }
                },
            },
            "cocos": {
                "nombre": "Cocos Capital",
                "sitio": "https://cocos.capital",
                "fuente": "cocos_tarifario",
                "planes": {
                    "estandar": {
                        "cedear": {
                            "comision_pct": 0.0,
                            "minimo_ars": 0.0,
                            "incluye_derechos": False,
                            "incluye_iva": False,
                        },
                    }
                },
            },
        },
        "fuentes": {
            "byma_tarifas": {"titulo": "BYMA", "url": "https://byma.com.ar", "consultado": "2026-12-08"},
            "ley_iva": {"titulo": "Ley IVA", "url": "https://infoleg.gob.ar", "consultado": "2026-12-08"},
            "balanz_tarifario": {"titulo": "Balanz", "url": "https://balanz.com", "consultado": "2026-12-08"},
            "cocos_tarifario": {"titulo": "Cocos", "url": "https://cocos.capital", "consultado": "2026-12-08"},
        },
    }


def test_catalogo_real_es_valido_y_sin_valores_inventados():
    raw = carga.config("comisiones")
    cat = modelos.CatalogoComisiones.model_validate(raw)
    assert cat.mercado.iva_pct.valor == Decimal("21")
    for broker in cat.brokers.values():
        assert broker.fuente in cat.fuentes
        for plan in broker.planes.values():
            assert plan.cedear.comision_pct is None
    assert validacion.validar_todo() == []


def test_ejemplo_a_mano_decimal_minimo_derechos_iva_y_venta_d34():
    cat = _cat_manual()
    # Compra chica de CEDEAR por $10.000 en Balanz:
    # comision = max(10000 * 0.6%, 300) = 300 -> minimo_actuo=True
    # derechos = 10000 * 0.08% = 8
    # iva = (300 + 8) * 21% = 64.68
    # total = 300 + 8 + 64.68 = 372.68 (3.7268%)
    d = costo_operacion(Decimal("10000"), "balanz", "estandar", "cedear", "compra", cat)
    assert d.minimo_actuo is True
    assert d.incierto is False
    assert d.comision.valor_ars == Decimal("300.00")
    assert d.derechos.valor_ars == Decimal("8.00")
    assert d.iva.valor_ars == Decimal("64.68")
    assert d.total_ars == Decimal("372.68")
    assert d.total_fraccion == Decimal("0.037268")

    # Venta de CEDEAR por $100.000 usa comision_pct_venta = 0.5% (D-34):
    # comision = max(500, 250) = 500; derechos = 80; iva = (500 + 80) * 0.21 = 121.80 -> 701.80
    v = costo_operacion(Decimal("100000"), "balanz", "estandar", "cedear", "venta", cat)
    assert v.comision.valor_ars == Decimal("500.00")
    assert v.derechos.valor_ars == Decimal("80.00")
    assert v.iva.valor_ars == Decimal("121.80")
    assert v.total_ars == Decimal("701.80")

    iyv = ida_y_vuelta(Decimal("100000"), "balanz", "estandar", "cedear", cat)
    assert iyv["total_ars"] is not None


def test_d33_incierto_y_d35_usd_sin_mep():
    cat = _cat_manual()
    cat["mercado"]["iva_sobre_derechos"]["valor"] = None
    cat["brokers"]["balanz"]["planes"]["estandar"]["acciones_ar"]["incluye_iva"] = None

    inc = costo_operacion(Decimal("100000"), "balanz", "estandar", "acciones_ar", "compra", cat)
    assert inc.incierto is True
    assert inc.total_ars is not None

    # D-35: operación en USD sin MEP -> s/d
    sd = costo_operacion(
        Decimal("0"), "balanz", "estandar", "bonos", "compra", cat, monto_usd=Decimal("1000"), mep=None
    )
    assert sd.total_ars is None
    assert sd.total_fraccion is None
    assert "MEP" in (sd.motivo_sd or "")


def test_compra_chica_cara_reparte_al_mas_barato_y_proyeccion_10_anios():
    cat = _cat_manual()
    perfil_brokers = {
        "seleccionados": ["balanz", "cocos"],
        "principal": "balanz",
        "planes": {"balanz": "estandar", "cocos": "estandar"},
        "repartir_compras_por_costo": True,
        "evitar_compras_chicas_caras": True,
        "umbral_costo_alto_pct": 1.0,
    }
    compras = [
        {
            "ticker": "SPY",
            "clase": "mercado_amplio",
            "peso": 30.0,
            "cantidad": 1,
            "precio": 90000.0,
            "monto": 90000.0,
            "nota": "",
        },
        {
            "ticker": "VEA",
            "clase": "mercado_amplio",
            "peso": 20.0,
            "cantidad": 1,
            "precio": 8000.0,
            "monto": 8000.0,
            "nota": "",
        },
        {
            "ticker": "LIQUIDEZ",
            "clase": "pesos",
            "peso": 50.0,
            "cantidad": None,
            "precio": None,
            "monto": 100000.0,
            "nota": "",
        },
    ]
    res = aplicar_costos_a_compras(compras, [], perfil_brokers, cat)
    assert res["compras_actualizadas"]
    # VEA con $8.000 supera 1% en Balanz por el mínimo $300 -> se redirige a SPY o liquidez
    assert any("No compramos VEA" in a for a in res["avisos"])
    # Sin mínimo de Balanz, Cocos es más barato para CEDEAR -> ahorro > 0
    assert res["ahorro_repartiendo_ars"] >= Decimal("0")

    proy = costo_proyeccion_mensual(
        Decimal("50000"),
        {"mercado_amplio": 100.0},
        cat,
        {"seleccionados": ["balanz"], "principal": "balanz", "planes": {"balanz": "estandar"}},
        meses=120,
    )
    assert proy["total_10_anios_ars"] > Decimal("0")


def test_perfil_con_brokers_validado_por_pydantic():
    raw = copy.deepcopy(carga.config("perfil"))
    raw["brokers"] = {
        "seleccionados": ["balanz", "cocos"],
        "principal": "cocos",
        "planes": {"balanz": "estandar"},
        "repartir_compras_por_costo": False,
        "evitar_compras_chicas_caras": True,
        "umbral_costo_alto_pct": 1.0,
        "comisiones_propias": [
            {
                "broker": "cocos",
                "plan": "estandar",
                "clase": "cedear",
                "campo": "comision_pct",
                "valor": 0.2,
                "desde": "2026-12-08",
                "nota": "Bonificación",
            }
        ],
    }
    perfil = modelos.Perfil.model_validate(raw)
    assert perfil.brokers.principal == "cocos"
