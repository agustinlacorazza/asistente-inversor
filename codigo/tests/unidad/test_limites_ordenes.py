"""Pruebas unitarias puras de límites operativos y calendario BA para órdenes (`v4` §4.4)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from inversor.dominio.ordenes.limites import (
    ORDENES_CONFIRMADAS,
    gasto_mensual_ba,
    validar_orden,
)


def test_sin_topes_cargados_rechaza() -> None:
    res = validar_orden(
        monto_ars=Decimal("50000"),
        lado="compra",
        precio_limite=Decimal("101"),
        precio_referencia=Decimal("100"),
        topes=None,
        ordenes_mes=[],
        ahora_utc=datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc),
    )
    assert not res.ok
    assert res.codigo == "sin_topes"


def test_limite_por_orden_y_mensual_cruzando_mes_en_buenos_aires() -> None:
    topes = {
        "max_por_orden_ars": "200000",
        "max_mensual_ars": "300000",
        "tolerancia_max_pct": "2",
    }
    # 01:30 UTC del 01/12/2026 son las 22:30 del 30/11/2026 en Buenos Aires (mes ANTERIOR, no suma a diciembre)
    # 03:30 UTC del 01/12/2026 son las 00:30 del 01/12/2026 en Buenos Aires (SÍ suma a diciembre)
    # 23:30 UTC del 31/12/2026 son las 20:30 del 31/12/2026 en Buenos Aires (SÍ suma a diciembre)
    ordenes = [
        {"estado": "ejecutada_manual", "monto_ars": "180000", "momento": "2026-12-01T01:30:00Z"},
        {"estado": "ejecutada_manual", "monto_ars": "120000", "momento": "2026-12-01T03:30:00Z"},
        {"estado": "cancelada", "monto_ars": "500000", "momento": "2026-12-10T15:00:00Z"},
    ]
    assert "ejecutada_manual" in ORDENES_CONFIRMADAS
    usado = gasto_mensual_ba(ordenes, ahora_utc=datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc))
    assert usado == Decimal("120000")

    # Compra de 180k + 120k usados = 300k <= 300k -> OK
    ok_lim = validar_orden(
        monto_ars=Decimal("180000"),
        lado="compra",
        precio_limite=Decimal("102"),
        precio_referencia=Decimal("100"),
        topes=topes,
        ordenes_mes=ordenes,
        ahora_utc=datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc),
    )
    assert ok_lim.ok

    # 181k + 120k = 301k > 300k -> excede mensual
    mal_mes = validar_orden(
        monto_ars=Decimal("181000"),
        lado="compra",
        precio_limite=Decimal("100"),
        precio_referencia=Decimal("100"),
        topes=topes,
        ordenes_mes=ordenes,
        ahora_utc=datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc),
    )
    assert not mal_mes.ok
    assert mal_mes.codigo == "max_mensual"

    # 201k > 200k max por orden -> excede por orden
    mal_orden = validar_orden(
        monto_ars=Decimal("201000"),
        lado="compra",
        precio_limite=Decimal("100"),
        precio_referencia=Decimal("100"),
        topes=topes,
        ordenes_mes=[],
        ahora_utc=datetime(2026, 12, 15, 15, 0, tzinfo=timezone.utc),
    )
    assert not mal_orden.ok
    assert mal_orden.codigo == "max_por_orden"


def test_tolerancia_en_ambos_lados_compra_y_venta() -> None:
    topes = {
        "max_por_orden_ars": "500000",
        "max_mensual_ars": "1000000",
        "tolerancia_max_pct": "2.0",
    }
    ahora = datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc)

    # Compra: <= 102 permitido, 102.50 rechazado
    assert validar_orden(
        monto_ars=Decimal("10000"),
        lado="compra",
        precio_limite=Decimal("102.00"),
        precio_referencia=Decimal("100.00"),
        topes=topes,
        ordenes_mes=[],
        ahora_utc=ahora,
    ).ok
    mal_c = validar_orden(
        monto_ars=Decimal("10000"),
        lado="compra",
        precio_limite=Decimal("102.50"),
        precio_referencia=Decimal("100.00"),
        topes=topes,
        ordenes_mes=[],
        ahora_utc=ahora,
    )
    assert not mal_c.ok
    assert mal_c.codigo == "desvio_precio"

    # Venta: >= 98 permitido, 97.50 rechazado
    assert validar_orden(
        monto_ars=Decimal("10000"),
        lado="venta",
        precio_limite=Decimal("98.00"),
        precio_referencia=Decimal("100.00"),
        topes=topes,
        ordenes_mes=[],
        ahora_utc=ahora,
    ).ok
    mal_v = validar_orden(
        monto_ars=Decimal("10000"),
        lado="venta",
        precio_limite=Decimal("97.50"),
        precio_referencia=Decimal("100.00"),
        topes=topes,
        ordenes_mes=[],
        ahora_utc=ahora,
    )
    assert not mal_v.ok
    assert mal_v.codigo == "desvio_precio"
