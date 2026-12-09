"""Saneamiento único de texto de terceros (S-35, T42, T49, 15/01 §5.3): tabla de casos y propiedades."""

from __future__ import annotations

import re
import unicodedata

import pytest
from hypothesis import given
from hypothesis import strategies as st
from inversor.dominio.observatorio import texto as t

PIEZAS_HOSTILES = [
    "<script>",
    "</script>",
    "<script>alert(1)",
    "<style>",
    "</style>",
    "<b>",
    "</b>",
    '<a href="javascript:x">',
    "<iframe src=x>",
    "<svg onload=x>",
    "<form>",
    "<!--",
    "-->",
    "<![CDATA[",
    "]]>",
    "&lt;script&gt;",
    "&amp;lt;b&amp;gt;",
    "&amp;",
    "&#x3c;b&#x3e;",
    "&#60;",
    "&#0;",
    "&#x202e;",
    "&amp",
    "&lt",
    "<",
    ">",
    "</",
    "<\u200bb>",
    "<documento",
    "</documento>",
    "< DOCUMENTO id=1>",
    "{{",
    "}}",
    "{{{",
    "}}}",
    "\u200b",
    "\u202e",
    "\u2066",
    "\ufeff",
    "\x00",
    "\x07",
    "\r\n",
    "\t",
    "\u2028",
    "\u0085",
    "e\u0301",
    "\u0338",
    "  ",
    "\n\n\n",
]

textos_hostiles = st.lists(st.one_of(st.sampled_from(PIEZAS_HOSTILES), st.text(max_size=6)), max_size=14).map("".join)


@pytest.mark.parametrize(
    ("crudo", "esperado"),
    [
        ("<p>Hola <b>mundo</b></p>", "Hola mundo"),
        ("Hola&nbsp;mundo", "Hola mundo"),
        ("a<br>b", "a\nb"),
        ("<p>uno</p><p>dos</p>", "uno\ndos"),
        ("<script>alert(1)</script>Texto", "Texto"),
        ("<style>p{color:red}</style>Texto", "Texto"),
        ("<noscript>no</noscript>Texto", "Texto"),
        ("<iframe src=x>dentro</iframe>Texto", "Texto"),
        ("<svg><text>dentro</text></svg>Texto", "Texto"),
        ("<form><input value=x>dentro</form>Texto", "Texto"),
        ("<script>sin cierre", ""),
        ("a<!-- comentario -->b", "ab"),
        ("&lt;script&gt;alert(1)&lt;/script&gt;ok", "ok"),
        ("&amp;lt;b&amp;gt;negrita", "negrita"),
        ("Tasa &amp; plazo", "Tasa & plazo"),
        ("a\u200bb\u202ec\ufeffd\u2066e", "abcde"),
        ("a\x00b\x07c", "abc"),
        ("a\tb", "a b"),
        ("uno\r\ndos\rtres", "uno\ndos\ntres"),
        ("e\u0301", "\u00e9"),
        ("a    b  \n\n\n\n  c", "a b\n\nc"),
        ("  borde  ", "borde"),
        ("<\u200bscript>x</script>", ""),
        ("inflación < 5% y > 3%", "inflación < 5% y > 3%"),
        ("", ""),
    ],
)
def test_sanear_texto_tabla(crudo, esperado):
    assert t.sanear_texto(crudo) == esperado


def test_sanear_texto_no_deja_pasar_etiquetas_decodificadas_dos_veces():
    salida = t.sanear_texto("&amp;lt;img src=x onerror=alert(1)&amp;gt;")
    assert re.search(r"<[A-Za-z/!?]", salida) is None


@given(textos_hostiles)
def test_sanear_texto_propiedades_s35(crudo):
    salida = t.sanear_texto(crudo)
    assert t.sanear_texto(salida) == salida, "idempotente"
    assert re.search(r"<[A-Za-z/!?]", salida) is None, "sin etiquetas"
    assert unicodedata.normalize("NFC", salida) == salida
    for ch in salida:
        categoria = unicodedata.category(ch)
        assert ch == "\n" or categoria not in ("Cc", "Cf", "Zl", "Zp"), f"carácter prohibido U+{ord(ch):04X}"
    assert salida == salida.strip()
    assert "  " not in salida and "\n\n\n" not in salida and " \n" not in salida and "\n " not in salida


@given(textos_hostiles)
def test_neutralizar_delimitadores_nunca_deja_delimitadores(crudo):
    salida = t.neutralizar_delimitadores(t.sanear_texto(crudo))
    assert re.search(r"<\s*/?\s*documento", salida, re.IGNORECASE) is None
    assert "{{" not in salida and "}}" not in salida
    assert t.neutralizar_delimitadores(salida) == salida


def test_neutralizar_delimitadores_casos():
    assert t.neutralizar_delimitadores("<documento id=3>") == "\u2039documento id=3>"
    assert t.neutralizar_delimitadores("</DOCUMENTO>") == "\u2039/DOCUMENTO>"
    assert "{{" not in t.neutralizar_delimitadores("{{ar.riesgo.valor}} y {{{x}}}")
    assert t.neutralizar_delimitadores("texto común") == "texto común"


def test_normalizar_quita_acentos_signos_y_mayusculas():
    assert t.normalizar("Inflación: ¡S&P 500, EE.UU.!") == "inflacion s p 500 ee uu"
    assert t.normalizar("  AÑO   Nuevo ") == "ano nuevo"
    assert t.normalizar("") == ""


def test_recortar_oracion_corta_en_el_limite_de_oracion_mas_cercano():
    texto = "Primera oración corta. Segunda oración un poco más larga. Tercera que no entra del todo bien."
    recortado, marca = t.recortar_oracion(texto, 60)
    assert marca is True
    assert recortado == "Primera oración corta. Segunda oración un poco más larga."
    assert len(recortado) <= 60


def test_recortar_oracion_sin_cortar_si_entra_y_con_corte_duro_sin_oraciones():
    assert t.recortar_oracion("Entra bien.", 50) == ("Entra bien.", False)
    sin_puntos = "palabra " * 30
    recortado, marca = t.recortar_oracion(sin_puntos.strip(), 40)
    assert marca is True and len(recortado) <= 40 and not recortado.endswith(" ")


def test_limites_por_campo_son_los_de_la_especificacion():
    assert (t.LIMITE_TITULO, t.LIMITE_RESUMEN, t.LIMITE_TEXTO) == (300, 2000, 40000)


def test_huella_texto_es_estable_y_normalizada():
    assert t.huella_texto("Título", "Resumen") == t.huella_texto("TÍTULO ", " resumen")
    assert t.huella_texto("a", "b") != t.huella_texto("b", "a")
    assert len(t.huella_texto("x")) == 64
