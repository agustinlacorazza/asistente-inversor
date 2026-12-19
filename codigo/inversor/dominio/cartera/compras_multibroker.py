"""La compra del aporte con varios brokers a la vez (B6, G24): una sola lista de compras y el costo en cada broker.

Pasos (los mismos en TypeScript):

1. Se normaliza la selección (`[]` = todos, orden del catálogo, ids desconocidos fuera).
2. Se arma la lista base **sin costos de broker** (`compras_con_modo` con `broker=None`): es una sola (OG-4 a).
3. Se mide esa lista en cada broker (`comparar_brokers`) y se elige el más barato con dato.
4. Si hay elegido, la lista final es la misma compra descontando **sus** costos de la liquidez (puede recortar lotes si
   la liquidez no alcanza); sin elegido, la lista base, sin descontar nada y con costo «s/d».
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any

from inversor.dominio.cartera.compras_con_costos import compras_con_modo
from inversor.dominio.costos.aplicacion_costos import _MAPA_CLASE_COSTO
from inversor.dominio.costos.comparar_brokers import comparar_brokers, ids_del_catalogo, normalizar_seleccion


def compras_multibroker(
    modo: str,
    filas: list[dict[str, Any]],
    aporte: Decimal | float | int | str,
    precios: dict[str, Any],
    *,
    brokers: Sequence[str] | str | None,
    principal: str | None,
    planes: Mapping[str, str] | None = None,
    plan_defecto: str = "estandar",
    catalogo_costos: dict[str, Any] | None,
    comisiones_propias: Sequence[dict[str, Any]] = (),
    tarifario: Sequence[dict[str, Any]] = (),
    lotes: dict[str, int] | None = None,
    tenencias: Sequence[dict[str, Any]] | None = None,
    umbral_rebalanceo_pp: float = 5.0,
) -> dict[str, Any]:
    """Devuelve `compras_con_modo` del broker elegido (`compras`) más la comparación entre brokers."""
    comunes: dict[str, Any] = {
        "lotes": lotes,
        "tenencias": tenencias,
        "umbral_rebalanceo_pp": umbral_rebalanceo_pp,
    }
    base = compras_con_modo(modo, filas, aporte, precios, broker=None, **comunes)
    seleccion = normalizar_seleccion(brokers, ids_del_catalogo(catalogo_costos))
    clase_costo_de_tk = {
        str(f["ticker"]): _MAPA_CLASE_COSTO.get(str(f.get("clase") or "mercado_amplio"), "cedear") for f in filas
    }
    comparacion = comparar_brokers(
        base["compras"],
        clase_costo_de_tk,
        aporte,
        seleccion,
        principal=principal,
        planes=dict(planes or {}),
        plan_defecto=plan_defecto,
        catalogo=catalogo_costos,
        comisiones_propias=comisiones_propias,
        tarifario=tarifario,
    )
    elegido = comparacion["broker_elegido"]
    if elegido is None:
        final = base
    else:
        plan_elegido = str((planes or {}).get(elegido) or plan_defecto)
        final = compras_con_modo(
            modo,
            filas,
            aporte,
            precios,
            broker=elegido,
            plan=plan_elegido,
            catalogo_costos=catalogo_costos,
            comisiones_propias=comisiones_propias,
            tarifario=tarifario,
            **comunes,
        )
    return {**comparacion, "compras": final}
