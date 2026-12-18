"""G7: los dólares sin invertir salen del optimizador y quedan solo para quien los pide a mano.

En pesos reales los dólares quietos tienen riesgo propio (el peso se aprecia o se deprecia contra la inflación): el
optimizador no los usa de refugio. Pero el ajuste a mano puede ponerlos, así que el límite del plan no los prohíbe.
"""

from __future__ import annotations

import copy

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import planes as app_planes
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.carga import planes_config
from inversor.dominio.planes import armado as planes_armado
from inversor.dominio.planes import calculo, frontera
from inversor.dominio.riesgo.escenarios import CLASES

from tests import base_de_prueba

DOLARES = CLASES.index("dolares")


def _generar(cfg):
    base = base_de_prueba.crear()
    try:
        perfil = cargar_perfil()
        return planes_armado.generar(app_planes._dia(RepositorioSQLite(base), perfil, cfg), perfil, cfg)
    finally:
        base.close()


@pytest.fixture(scope="module")
def por_defecto():
    return _generar(planes_config())


def test_por_defecto_el_optimizador_no_usa_dolares_quietos():
    assert planes_config()["optimizar_dolares"] is False


def _dentro(paquete, perfil, h):
    return {c: [{"q": q} for q in d.values()] for c, d in paquete["dentro_de_clase"][perfil][h].items()}


def _frontera(paquete, perfil, h, cfg, con_topes=True):
    """La frontera de un perfil y plazo, con el mismo tope que usa el plan."""
    tope = paquete["topes"][perfil][h]["defecto"]
    resultado = frontera.fronteras(
        paquete["escenarios_real"][h],
        paquete["esperado_real"][h],
        _dentro(paquete, perfil, h),
        cfg,
        cargar_perfil(),
        tuple([0] * len(CLASES)),
        paquete["nivel"],
        {perfil: tope} if con_topes else None,
    )
    return resultado[perfil][2], tope


def test_si_algun_reparto_sin_dolares_entra_en_el_tope_ningun_punto_los_usa(por_defecto):
    paquete, cfg = por_defecto["paquete"], planes_config()
    vistos = 0
    for perfil in ("moderado", "alto"):
        for h in paquete["limites"][perfil]:
            curva, tope = _frontera(paquete, perfil, h, cfg)
            if any(w[DOLARES] == 0 and cvar <= tope + 1e-9 for w, _, cvar in curva):
                assert all(w[DOLARES] == 0 for w, _, _ in curva), (perfil, h)
                vistos += 1
    assert vistos


def test_los_dolares_son_el_ultimo_recurso_cuando_nada_mas_entra_en_el_tope(por_defecto):
    """Dejar sin plan a quien tiene un reparto posible es peor que usarlos con un aviso."""
    paquete, cfg = por_defecto["paquete"], planes_config()
    con_dolares = []
    for perfil in ("moderado", "alto"):
        for h in paquete["limites"][perfil]:
            sin_topes, tope = _frontera(paquete, perfil, h, cfg, con_topes=False)
            if not any(cvar <= tope + 1e-9 for _, _, cvar in sin_topes):
                curva, _ = _frontera(paquete, perfil, h, cfg)
                assert any(w[DOLARES] > 0 and cvar <= tope + 1e-9 for w, _, cvar in curva), (perfil, h)
                con_dolares.append((perfil, int(h)))
    for plan in por_defecto["planes"]:
        if (plan["perfil"], plan["horizonte"]) in con_dolares:
            if plan["estado"] == "sin_plan":
                # Con dólares tampoco hay un reparto que le gane a la inflación: el piso (G9) lo descarta.
                assert "inflación" in plan["motivo"]
                continue
            assert plan["clases"].get("dolares", 0) > 0
            assert any("dólares sin invertir" in a for a in plan["avisos"]), plan["avisos"]
        else:
            assert plan["clases"].get("dolares", 0) == 0


def test_apagados_en_la_configuracion_no_entran_ni_como_ultimo_recurso():
    cfg = copy.deepcopy(planes_config())
    cfg["permitir_dolares"] = False
    resultado = _generar(cfg)
    for plan in resultado["planes"]:
        assert plan["clases"].get("dolares", 0) == 0


def test_el_limite_del_plan_no_los_prohibe_porque_el_ajuste_a_mano_puede_pedirlos(por_defecto):
    paquete = por_defecto["paquete"]
    for perfil, plazos in paquete["limites"].items():
        for h, lim in plazos.items():
            if perfil == "largo":
                continue
            assert lim["max_clase"]["dolares"] == 100, (perfil, h)


def test_el_ajuste_a_mano_con_dolares_no_infringe_el_limite(por_defecto):
    paquete = por_defecto["paquete"]
    h = next(iter(paquete["limites"]["moderado"]))
    salida = calculo.calcular(paquete, "moderado", int(h), 1_000_000, manual={"liquidez": 70, "dolares": 30})
    assert not [i for i in salida["infracciones"] if i["clave"] == "dolares"]
    assert salida["clases"]["dolares"] == 30


def test_la_grilla_no_reparte_en_clases_con_maximo_cero():
    from inversor.dominio.planes import planificador as pl

    m = {"R": [[0.01 * (k + 1) * (i - 1) for k in range(len(CLASES))] for i in range(3)], "p": [0.3, 0.4, 0.3]}
    mu = [0.01] * len(CLASES)
    ev = pl.Evaluador(m, mu, 0.95)
    maximo = {c: 100.0 for c in CLASES}
    maximo["dolares"] = 0.0
    lim = {
        "max_clase": maximo,
        "renta_variable": 100,
        "argentina": 100,
        "tesoro": 100,
        "liquidez_minima": 0,
    }
    puntos = pl.grilla(ev, lim, 50)
    assert puntos
    assert all(w[DOLARES] == 0 for w in puntos)
