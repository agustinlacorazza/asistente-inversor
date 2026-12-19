"""Pruebas unitarias de `compras_con_costos.py` (modos de rebalanceo y costos por broker, v4 §4.2)."""

from __future__ import annotations

from decimal import Decimal

from inversor.config.carga import config as cargar_config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.cartera.asignacion import LIQUIDEZ, compras, construir
from inversor.dominio.cartera.compras_con_costos import compras_con_modo


def _filas_y_precios():
    perfil = cargar_perfil()
    bonos = [
        {
            "ticker": "GD29",
            "tir": 0.12,
            "duracion": 1.1,
            "ley": "ny",
            "volumen": 1000,
            "spread": 0.05,
            "precio_ars": 119000.0,
        },
        {
            "ticker": "AL30",
            "tir": 0.15,
            "duracion": 1.4,
            "ley": "local",
            "volumen": 1000,
            "spread": 0.06,
            "precio_ars": 100000.0,
        },
    ]
    letras = [
        {
            "ticker": "S30E7",
            "tem": 0.025,
            "equilibrio": 1700.0,
            "dias": 60,
            "volumen": 2_000_000_000.0,
            "real": 0.005,
            "vence": "2027-01-30",
            "precio": 105.0,
        }
    ]
    filas, _ = construir(perfil, bonos, letras)
    precios = {
        "SPY": 20000.0,
        "VEA": 12000.0,
        "QQQ": 30000.0,
        "XLE": 18000.0,
        "GLD": 25000.0,
        "GD29": 1190.0,
        "AL30": 1000.0,
        "S30E7": 1.05,
    }
    return filas, precios


def test_aislado_coincide_con_compras_sin_broker() -> None:
    filas, precios = _filas_y_precios()
    res = compras_con_modo("aislado", filas, Decimal("500000"), precios)
    ref_lista, ref_sin = compras(filas, 500000, precios)

    assert res["costo_total"] is None  # G24 (OG-4 d): sin broker el costo es «s/d», no 0
    assert res["avisos"] == []
    por_t_res = {x["ticker"]: x for x in res["compras"]}
    por_t_ref = {x["ticker"]: x for x in ref_lista}
    for tk, ref_item in por_t_ref.items():
        assert por_t_res[tk]["cantidad"] == ref_item["cantidad"]
        assert Decimal(por_t_res[tk]["monto"]) == Decimal(f"{ref_item['monto']:.2f}")
    assert Decimal(res["sin_asignar"]) == Decimal(f"{ref_sin:.2f}")


def test_rebalanceo_sin_tenencias_equivale_a_aislado() -> None:
    filas, precios = _filas_y_precios()
    r_aislado = compras_con_modo("aislado", filas, Decimal("500000"), precios)
    r_reb = compras_con_modo("rebalanceo_compra", filas, Decimal("500000"), precios, tenencias=[])
    assert r_reb["compras"] == r_aislado["compras"]
    assert r_reb["sin_asignar"] == r_aislado["sin_asignar"]


def test_rebalanceo_solo_comprar_no_compra_excedido_y_compra_venta_vende() -> None:
    filas, precios = _filas_y_precios()
    # SPY pesa 20% objetivo, pero en cartera vale 600.000 de 1.000.000 (60%)
    tenencias = [
        {"ticker": "SPY", "cantidad": 30, "valor_ars": "600000.00", "clase": "mercado_amplio"},
        {"ticker": "VEA", "cantidad": 10, "valor_ars": "120000.00", "clase": "mercado_amplio"},
        {"ticker": "GD29", "cantidad": 100, "valor_ars": "119000.00", "clase": "bonos_usd"},
        {"ticker": "AL30", "cantidad": 100, "valor_ars": "100000.00", "clase": "bonos_usd"},
    ]
    solo_comp = compras_con_modo(
        "rebalanceo_compra",
        filas,
        Decimal("300000"),
        precios,
        tenencias=tenencias,
        umbral_rebalanceo_pp=5.0,
    )
    spy_solo = next((x for x in solo_comp["compras"] if x["ticker"] == "SPY"), None)
    assert spy_solo is None or (spy_solo["cantidad"] or 0) == 0

    comp_vta = compras_con_modo(
        "rebalanceo_compra_venta",
        filas,
        Decimal("300000"),
        precios,
        tenencias=tenencias,
        umbral_rebalanceo_pp=5.0,
    )
    ventas = [x for x in comp_vta["compras"] if x["lado"] == "venta"]
    assert len(ventas) >= 1
    assert ventas[0]["ticker"] == "SPY"
    assert ventas[0]["cantidad"] < 0
    # Ventas listadas primero
    assert comp_vta["compras"][0]["lado"] == "venta"


def test_costos_reales_descuentan_del_aporte_sin_liquidez_negativa() -> None:
    filas, precios = _filas_y_precios()
    cat = cargar_config("comisiones")
    # Inyectamos comisiones altas para verificar recorte automatico y liquidez >= 0
    propias = [
        {"broker": "balanz", "plan": "estandar", "clase": "cedear", "campo": "comision_pct", "valor": 5.0},
        {"broker": "balanz", "plan": "estandar", "clase": "bonos", "campo": "comision_pct", "valor": 5.0},
        {"broker": "balanz", "plan": "estandar", "clase": "letras", "campo": "comision_pct", "valor": 5.0},
        {"broker": "balanz", "plan": "estandar", "clase": "cedear", "campo": "incluye_derechos", "valor": True},
        {"broker": "balanz", "plan": "estandar", "clase": "cedear", "campo": "incluye_iva", "valor": True},
        {"broker": "balanz", "plan": "estandar", "clase": "bonos", "campo": "incluye_derechos", "valor": True},
        {"broker": "balanz", "plan": "estandar", "clase": "bonos", "campo": "incluye_iva", "valor": True},
        {"broker": "balanz", "plan": "estandar", "clase": "letras", "campo": "incluye_derechos", "valor": True},
        {"broker": "balanz", "plan": "estandar", "clase": "letras", "campo": "incluye_iva", "valor": True},
    ]
    res = compras_con_modo(
        "aislado",
        filas,
        Decimal("500000"),
        precios,
        broker="balanz",
        plan="estandar",
        catalogo_costos=cat,
        comisiones_propias=propias,
    )
    assert res["costo_total"] is not None
    assert Decimal(res["costo_total"]) > Decimal("0")
    liq = next(x for x in res["compras"] if x["ticker"] == LIQUIDEZ)
    assert Decimal(liq["monto"]) >= Decimal("0")
    gasto_compras = sum(
        Decimal(x["monto"]) for x in res["compras"] if x["ticker"] != LIQUIDEZ and x["lado"] == "compra"
    )
    assert gasto_compras + Decimal(res["costo_total"]) + Decimal(liq["monto"]) <= Decimal("500000.01")


def test_comision_sin_dato_nunca_es_cero_y_emite_aviso() -> None:
    filas, precios = _filas_y_precios()
    cat = cargar_config("comisiones")  # balanz en comisiones.json tiene null (sin dato)
    res = compras_con_modo(
        "aislado",
        filas,
        Decimal("500000"),
        precios,
        broker="balanz",
        plan="estandar",
        catalogo_costos=cat,
    )
    assert res["costo_total"] is None
    assert any("Cargá la comisión de balanz en Mi cartera / Costos" in av for av in res["avisos"])
