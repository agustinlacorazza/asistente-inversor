"""Pruebas de propiedades (Hypothesis) sobre rebalanceo por flujo (`12` E12 y `05` §10)."""

from __future__ import annotations

from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st
from inversor.dominio.cartera.asignacion import CLASES
from inversor.dominio.cartera.rebalanceo import rebalancear_con_flujo

LISTA_CLASES = tuple(CLASES.keys())


@st.composite
def _escenarios_cartera(draw):
    valores_crudos = draw(
        st.lists(
            st.decimals(min_value=Decimal("0"), max_value=Decimal("50000"), places=2),
            min_size=len(LISTA_CLASES),
            max_size=len(LISTA_CLASES),
        )
    )
    pesos_crudos = draw(
        st.lists(
            st.integers(min_value=1, max_value=100),
            min_size=len(LISTA_CLASES),
            max_size=len(LISTA_CLASES),
        )
    )
    suma_pesos = Decimal(sum(pesos_crudos))
    objetivos = {c: Decimal(p) / suma_pesos for c, p in zip(LISTA_CLASES, pesos_crudos)}
    valores = {c: v for c, v in zip(LISTA_CLASES, valores_crudos)}
    aporte = draw(st.decimals(min_value=Decimal("0.01"), max_value=Decimal("25000"), places=2))
    ccl = draw(st.decimals(min_value=Decimal("500"), max_value=Decimal("5000"), places=2))
    return valores, objetivos, aporte, ccl


@given(escenario=_escenarios_cartera())
def test_aporte_no_aumenta_desvio_de_clases_por_encima_ni_excede_aporte(escenario):
    """Propiedad E12: ninguna clase ya sobreponderada aumenta su desvío ni recibe compra excedente."""
    valores, objetivos, aporte, ccl = escenario
    resultado = rebalancear_con_flujo(valores, objetivos, aporte, ccl, permitir_ventas=False)

    total_compras = sum((r.compra_usd for r in resultado), Decimal("0"))
    assert total_compras <= aporte
    assert all(r.compra_usd >= Decimal("0") for r in resultado)
    assert all(r.venta_usd == Decimal("0") for r in resultado)

    total_antes = sum(valores.values(), Decimal("0"))
    total_despues = total_antes + total_compras
    if total_antes > Decimal("0") and total_despues > Decimal("0"):
        eps = Decimal("0.0001")
        for r in resultado:
            v_antes = valores[r.clase]
            peso_antes = v_antes / total_antes
            obj = objetivos[r.clase]
            if peso_antes > obj:
                peso_despues = (v_antes + r.compra_usd) / total_despues
                desvio_antes = peso_antes - obj
                desvio_despues = peso_despues - obj
                assert desvio_despues <= desvio_antes + eps


@given(escenario=_escenarios_cartera())
def test_rebalanceo_es_determinista(escenario):
    """Mismas entradas generan idéntico resultado en cada corrida."""
    valores, objetivos, aporte, ccl = escenario
    r1 = rebalancear_con_flujo(valores, objetivos, aporte, ccl, permitir_ventas=False)
    r2 = rebalancear_con_flujo(valores, objetivos, aporte, ccl, permitir_ventas=False)
    assert r1 == r2
