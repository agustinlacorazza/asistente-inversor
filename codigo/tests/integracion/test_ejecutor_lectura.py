"""G17: el ejecutor de la lectura crea la pasarela con el motor y el respaldo que pidió la persona."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from inversor.api import dependencias as deps


class _Repo:
    def leer_corrida(self, cid):
        return {"fecha": "2026-12-08"} if cid == 1 else None


def _ctx(**opts):
    return SimpleNamespace(opts=opts, cancelado=lambda: False, trabajo_id="t1", detalle=lambda *a, **k: None)


def test_pasa_proveedor_y_respaldo_a_la_pasarela(monkeypatch):
    vistos = {}

    def _pas(**kw):
        vistos["pasarela"] = kw
        return object()

    def _rehacer(repo, cid, datos, perfil, pasarela, **kw):
        vistos["rehacer"] = kw
        return {"estado": "lista", "analisis_version": 7}

    monkeypatch.setattr(deps, "crear_pasarela_ia", _pas)
    monkeypatch.setattr(deps.lectura_observatorio, "rehacer_lectura", _rehacer)
    res = deps.ejecutar_lectura_observatorio_trabajo(
        _Repo(), _ctx(corrida_id=1, proveedor="local", permitir_respaldo_externo=False)
    )
    assert res == {"analisis_version": 7}
    assert vistos["pasarela"]["proveedor"] == "local"
    assert vistos["pasarela"]["permitir_respaldo_externo"] is False
    assert vistos["rehacer"]["proveedor"] == "local"


def test_sin_material_el_trabajo_falla_con_el_motivo(monkeypatch):
    monkeypatch.setattr(deps, "crear_pasarela_ia", lambda **kw: object())
    monkeypatch.setattr(
        deps.lectura_observatorio,
        "rehacer_lectura",
        lambda *a, **k: {"estado": "no_disponible", "motivo": "No hay noticias descargadas."},
    )
    with pytest.raises(ValueError, match="No hay noticias"):
        deps.ejecutar_lectura_observatorio_trabajo(_Repo(), _ctx(corrida_id=1))


def test_la_consulta_tambien_respeta_el_respaldo_pedido(monkeypatch):
    vistos = {}
    monkeypatch.setattr(deps, "crear_pasarela_ia", lambda *a, **kw: vistos.update(a=a, kw=kw) or object())
    monkeypatch.setattr(deps.consulta_ia, "consultar", lambda *a, **k: {"ok": True})
    deps.ejecutar_consulta_ia_trabajo(
        _Repo(),
        _ctx(corrida_id=1, proveedor="local", pregunta_saneada="x", permitir_respaldo_externo=True),
    )
    assert vistos["a"] == ("local",) or vistos["kw"].get("proveedor") == "local"
    assert vistos["kw"].get("permitir_respaldo_externo") is True
