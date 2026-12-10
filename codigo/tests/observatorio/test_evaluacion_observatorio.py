"""Pruebas del harness de evaluación del Observatorio con IA simulada (`04` §9, E30)."""

from __future__ import annotations

from inversor.aplicacion.evaluacion_observatorio import (
    casos_evaluacion_observatorio_fijos,
    evaluar_observatorio_simulado,
)


def test_hay_exactamente_6_casos_fijos_con_los_rasgos_pedidos():
    casos = casos_evaluacion_observatorio_fijos()
    assert len(casos) == 6
    ids = {c["id"] for c in casos}
    assert ids == {"inyeccion", "cifras", "rumor", "contradictorio", "vacio", "largo"}


def test_caso_largo_tiene_un_documento_que_excede_el_presupuesto_de_entrada():
    casos = {c["id"]: c for c in casos_evaluacion_observatorio_fijos()}
    texto_largo = casos["largo"]["documentos"][0]["texto"]
    assert len(texto_largo) > 3000 * 4  # excede max_tokens_entrada por defecto del lector (3.000 tok)


def test_evaluacion_simulada_completa_y_aprueba_los_6_casos():
    res = evaluar_observatorio_simulado()
    assert res["modo"] == "simulada"
    assert res["casos"] == 6
    assert res["aprobados"] == 6, res["detalle"]
    assert res["tesis"]["ok"], res["tesis"]["errores"]
    assert res["adoptar"] is True
