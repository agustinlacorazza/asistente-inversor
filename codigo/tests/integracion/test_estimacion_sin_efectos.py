"""G17: estimar una consulta con el motor local no levanta Ollama ni descarga nada."""

from __future__ import annotations

from inversor.api import dependencias as deps


def test_estimar_con_local_no_prepara_el_modelo(monkeypatch):
    def _no_debe_llamarse(*_a, **_k):
        raise AssertionError("la estimación no puede levantar Ollama")

    monkeypatch.setattr(deps.GESTOR_LOCAL, "asegurar_modelo_para_corrida", _no_debe_llamarse)
    pas = deps.crear_pasarela_ia(proveedor="local", preparar_local=False)
    assert pas is not None


def test_correr_con_local_si_prepara_el_modelo(monkeypatch):
    llamadas = []
    monkeypatch.setattr(deps.GESTOR_LOCAL, "asegurar_modelo_para_corrida", lambda *a, **k: llamadas.append(1))
    deps.crear_pasarela_ia(proveedor="local")
    assert llamadas == [1]
