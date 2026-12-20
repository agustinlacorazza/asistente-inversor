"""G26: el generador de escalas OKLCH da exactamente las tablas de la especificación y tokens.css las respeta."""

import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "scripts"))

import generar_escalas as g  # noqa: E402
from css_tokens import contraste_hex, parsear, resolver, resolver_todo, temas  # noqa: E402

ESPERADAS = json.loads((RAIZ / "codigo" / "tests" / "datos_sinteticos" / "escalas_g26.json").read_text("utf-8"))
RUTA_TOKENS = RAIZ / "interfaz" / "src" / "estilos" / "tokens.css"


@pytest.fixture(scope="module")
def escalas():
    return g.generar()


def test_hay_trece_escalas_de_doce_pasos(escalas):
    # gris, azul, verde, ámbar, rojo y las 8 series (la especificación dice «14»: son 13 escalas)
    assert len(g.ORDEN) == 13
    assert set(ESPERADAS) == set(g.ORDEN)
    assert all(len(escalas[(e, m)]) == 12 for e in g.ORDEN for m in g.MODOS)


@pytest.mark.parametrize("escala", g.ORDEN)
@pytest.mark.parametrize("modo", g.MODOS)
def test_hex_igual_a_la_tabla_1_3_de_la_especificacion(escalas, escala, modo):
    assert [r["hex"] for r in escalas[(escala, modo)]] == ESPERADAS[escala][modo]


def test_es_determinista():
    assert g.generar() == g.generar()


def test_la_croma_nunca_sale_del_gamut(escalas):
    for filas in escalas.values():
        for r in filas:
            assert g.en_gamut(g.oklch_a_lineal(r["L"], r["C"], r["h"]), 5e-3), r


def test_anclas_de_las_series_son_los_colores_actuales(escalas):
    for nombre, p in g.SERIES.items():
        assert escalas[(nombre, "claro")][8]["hex"] == p["claro"]
        assert escalas[(nombre, "oscuro")][8]["hex"] == p["oscuro"]


@pytest.mark.parametrize("modo", g.MODOS)
def test_gris_cumple_los_objetivos_de_contraste(escalas, modo):
    gris = {r["paso"]: r["hex"] for r in escalas[("gris", modo)]}
    fondos = [gris[1], gris[2], gris[3]]
    o = g.OBJ["gris"][modo]
    for paso, minimo in ((8, o["p8"]), (10, o["p10"]), (11, o["p11"]), (12, o["p12"])):
        assert min(contraste_hex(gris[paso], f) for f in fondos) >= minimo, (modo, paso)


@pytest.mark.parametrize("modo", g.MODOS)
def test_azul_exige_blanco_sobre_el_solido(escalas, modo):
    azul = {r["paso"]: r["hex"] for r in escalas[("azul", modo)]}
    minimo = g.SEMANTICAS["azul"]["blanco"][modo]
    assert contraste_hex("#ffffff", azul[9]) >= minimo
    assert contraste_hex("#ffffff", azul[10]) >= (4.6 if modo == "oscuro" else minimo - 1)


def test_tokens_css_coincide_con_lo_generado():
    assert g.verificar() == []


def test_verificar_detecta_un_hex_editado_a_mano():
    css = RUTA_TOKENS.read_text(encoding="utf-8").replace("--gris-3: #eceff2;", "--gris-3: #eceff3;", 1)
    errores = g.verificar(css)
    assert errores and "gris-3" in errores[0]


def test_verificar_detecta_region_faltante_y_pasos_de_menos():
    css = RUTA_TOKENS.read_text(encoding="utf-8")
    assert any("falta la región" in e for e in g.verificar(css.replace("@generado:inicio primitivas-claro", "x")))
    sin_un_paso = css.replace("  --rojo-5: #ffd2cc;\n", "", 1)
    assert g.verificar(sin_un_paso)


def test_css_reescribe_las_primitivas_y_deja_el_resto(tmp_path):
    original = RUTA_TOKENS.read_text(encoding="utf-8")
    roto = original.replace("--azul-9: #1f5ed9;", "--azul-9: #000000;", 1)
    ruta = tmp_path / "tokens.css"
    ruta.write_text(roto, encoding="utf-8")
    assert g.principal(["--verificar", "--ruta", str(ruta)]) == 1
    assert g.principal(["--css", "--ruta", str(ruta)]) == 0
    assert ruta.read_text(encoding="utf-8") == original
    assert g.principal(["--verificar", "--ruta", str(ruta)]) == 0


def test_md_imprime_las_tablas(capsys):
    assert g.principal(["--md"]) == 0
    salida = capsys.readouterr().out
    assert "#### gris" in salida and "`#fcfdff`" in salida and "#### serie-8" in salida


def test_las_primitivas_de_impresion_son_las_de_claro(escalas):
    hoja = parsear(RUTA_TOKENS.read_text(encoding="utf-8"))
    impresion = temas(hoja)["impresion"]
    for esc in g.ORDEN:
        for r in escalas[(esc, "claro")]:
            assert impresion[g.nombre_var(esc, r["paso"])] == r["hex"]


def test_resolver_sigue_var_y_corta_ciclos():
    mapa = {"--a": "var(--b)", "--b": "#112233", "--c": "var(--d)", "--d": "var(--c)"}
    assert resolver("var(--a)", mapa) == "#112233"
    assert resolver("var(--c)", mapa).startswith("var(--")
    assert resolver("var(--falta)", mapa) == "var(--falta)"
    assert resolver_todo(mapa)["--a"] == "#112233"
