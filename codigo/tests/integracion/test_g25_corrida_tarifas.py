"""G25 · B3: el paso «Tarifas de brokers» de la corrida. Un fallo no detiene la corrida y se avisa que se usan las
últimas tarifas guardadas. Sin red: la descarga de fuentes y la de tarifas son funciones simuladas."""

from __future__ import annotations

import pytest
import time_machine
from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import corrida_mensual

RELOJ = "2026-12-08 15:00:00-03:00"


def _correr(copia, *, tarifas_fn, actualizar=True):
    pasos: list[tuple[str, str]] = []
    repo = RepositorioSQLite.abrir(copia)
    try:
        with time_machine.travel(RELOJ, tick=False):
            datos = corrida_mensual.mensual(
                repo,
                actualizar=actualizar,
                guardar=False,
                log=lambda _: None,
                avisar=lambda tipo, paso, estado, **_: pasos.append((paso, estado)),
                actualizar_fuentes=lambda *a, **k: [],
                actualizar_tarifas_fn=tarifas_fn,
            )
    finally:
        repo.cerrar()
    return datos, pasos


def test_el_paso_tarifas_corre_despues_de_la_descarga_y_suma_sus_avisos(copia_base_sintetica):
    llamadas = []

    def fn(repo, *, log):
        llamadas.append(1)
        return ["Costos de InvertirOnline al 16/12/2026."]

    datos, pasos = _correr(copia_base_sintetica, tarifas_fn=fn)
    assert llamadas == [1]
    assert ("tarifas", "empieza") in pasos and ("tarifas", "termina") in pasos
    assert (
        pasos.index(("descarga", "termina")) < pasos.index(("tarifas", "empieza")) < pasos.index(("calidad", "empieza"))
    )
    assert "Costos de InvertirOnline al 16/12/2026." in datos["avisos"]


def test_un_tarifario_caido_no_detiene_la_corrida_y_se_avisa(copia_base_sintetica):
    def fn(repo, *, log):
        raise ConnectionError("sin red")

    datos, pasos = _correr(copia_base_sintetica, tarifas_fn=fn)
    assert datos["estado"] in ("ok", "parcial", "sin_recomendacion")
    assert any("se usan las últimas guardadas" in a for a in datos["avisos"])
    assert ("tarifas", "termina") in pasos


@pytest.mark.parametrize("variante", ["sin_actualizar", "sin_funcion"])
def test_sin_bajar_datos_o_sin_adaptador_el_paso_se_omite(copia_base_sintetica, variante):
    def fn(repo, *, log):  # pragma: no cover - no debe llamarse
        raise AssertionError("no se actualiza")

    if variante == "sin_actualizar":
        datos, pasos = _correr(copia_base_sintetica, tarifas_fn=fn, actualizar=False)
    else:
        datos, pasos = _correr(copia_base_sintetica, tarifas_fn=None)
    assert ("tarifas", "omitido") in pasos
    assert not any("Tarifas de brokers" in a for a in datos["avisos"])
