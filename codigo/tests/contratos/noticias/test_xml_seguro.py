"""XML endurecido sin dependencias nuevas (DO-06, S-34, T38): corpus de documentos maliciosos y casos válidos."""

from __future__ import annotations

import pytest
from inversor.adaptadores.fuentes.noticias import xml_seguro
from inversor.nucleo.errores import ErrorFuente, ExpatVieja, XmlRechazado

RSS_MINIMO = (
    '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Ejemplo inventado</title>'
    "<item><title>ejemplo inventado</title><link>https://ejemplo.test/a</link></item></channel></rss>"
)


def _con_doctype(declaracion: str) -> bytes:
    return f'<?xml version="1.0"?>{declaracion}<rss version="2.0"><channel><title>&x;</title></channel></rss>'.encode()


def test_parsea_un_rss_valido_y_cuenta_elementos():
    arbol = xml_seguro.parsear(RSS_MINIMO.encode("utf-8"))
    assert arbol.raiz.tag == "rss"
    assert arbol.truncado is False
    assert arbol.elementos == 6
    assert xml_seguro.nombre_local("{http://www.w3.org/2005/Atom}entry") == "entry"
    assert xml_seguro.nombre_local("item") == "item"


@pytest.mark.timeout(20)
@pytest.mark.parametrize(
    "documento",
    [
        pytest.param(
            _con_doctype('<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///etc/passwd">]>'), id="entidad_externa_file"
        ),
        pytest.param(
            _con_doctype('<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///C:/Windows/win.ini">]>'), id="entidad_windows"
        ),
        pytest.param(_con_doctype('<!DOCTYPE rss SYSTEM "http://127.0.0.1:1/dtd.dtd">'), id="dtd_externa"),
        pytest.param(_con_doctype("<!DOCTYPE rss [<!ENTITY x 'interna'>]>"), id="subconjunto_interno"),
        pytest.param(_con_doctype('<!doctype rss [<!entity x "minuscula">]>'), id="minusculas"),
        pytest.param(_con_doctype('<!DoCtYpE rss [<!EnTiTy x "mixta">]>'), id="mayusculas_mixtas"),
        pytest.param(
            _con_doctype(
                '<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">'
                '<!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">]>'
            ),
            id="billion_laughs",
        ),
        pytest.param(
            '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE rss [<!ENTITY x "utf16">]><rss><channel/></rss>'.encode(
                "utf-16"
            ),
            id="utf16_con_bom",
        ),
        pytest.param(
            '<?xml version="1.0" encoding="UTF-16BE"?><!ENTITY x "be"><rss><channel/></rss>'.encode("utf-16-be"),
            id="utf16_sin_bom",
        ),
        pytest.param(
            '<?xml version="1.0"?><!DOCTYPE rss><rss/>'.encode("utf-32"),
            id="utf32",
        ),
    ],
)
def test_rechaza_doctype_y_entidades_sin_analizar(documento):
    with pytest.raises(XmlRechazado) as exc:
        xml_seguro.parsear(documento)
    assert exc.value.codigo == "observatorio_xml_rechazado"
    assert isinstance(exc.value, ErrorFuente)
    assert "passwd" not in str(exc.value) and "win.ini" not in str(exc.value)


def test_rechaza_dtd_externa_sin_intentar_conectarse(monkeypatch):
    import socket

    def no_conectar(*_a, **_k):
        raise AssertionError("el analizador intentó abrir una conexión")

    monkeypatch.setattr(socket.socket, "connect", no_conectar)
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear(_con_doctype('<!DOCTYPE rss SYSTEM "http://127.0.0.1:1/dtd.dtd">'))


def test_rechaza_documentos_de_mas_de_2_mb():
    relleno = b"x" * (3 * 1024 * 1024)
    with pytest.raises(XmlRechazado, match="tamaño"):
        xml_seguro.parsear(b"<rss><channel><title>" + relleno + b"</title></channel></rss>")


def test_acepta_justo_el_limite_de_tamano():
    base = b"<rss><channel><title>"
    cierre = b"</title></channel></rss>"
    relleno = b"a" * (xml_seguro.MAX_BYTES - len(base) - len(cierre))
    arbol = xml_seguro.parsear(base + relleno + cierre)
    assert arbol.raiz.tag == "rss"


@pytest.mark.timeout(30)
def test_mas_de_20000_elementos_planos_corta_y_avisa_sin_perder_lo_leido():
    cuerpo = b"<rss><channel>" + b"<item><title>ejemplo inventado</title></item>" * 15000 + b"</channel></rss>"
    arbol = xml_seguro.parsear(cuerpo)
    assert arbol.truncado is True
    assert arbol.elementos == xml_seguro.MAX_ELEMENTOS + 1
    canal = arbol.raiz[0]
    completos = [i for i in canal if id(i) not in arbol.abiertos]
    assert 0 < len(completos) < 15000
    assert all(i[0].text == "ejemplo inventado" for i in completos)


@pytest.mark.timeout(30)
def test_30000_elementos_anidados_se_rechazan_por_profundidad_sin_colgar():
    cuerpo = b"<a>" * 30000 + b"</a>" * 30000
    with pytest.raises(XmlRechazado, match="profundidad"):
        xml_seguro.parsear(cuerpo)


def test_xml_truncado_o_mal_formado_se_rechaza():
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear(RSS_MINIMO.encode()[:-20])
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear(b"<rss><channel></rss>")
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear(b"")
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear(b"esto no es xml")


def test_entidad_no_definida_es_error_y_las_cinco_predefinidas_funcionan():
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear(b"<rss><channel><title>&desconocida;</title></channel></rss>")
    arbol = xml_seguro.parsear(
        b"<rss><channel><title>a &amp; b &lt; c &gt; d &quot;e&quot; &apos;f&apos;</title></channel></rss>"
    )
    assert arbol.raiz[0][0].text == "a & b < c > d \"e\" 'f'"


def test_codificacion_declarada_se_respeta_y_sin_declarar_es_utf8():
    iso = '<?xml version="1.0" encoding="ISO-8859-1"?><rss><channel><title>inflación</title></channel></rss>'
    assert xml_seguro.parsear(iso.encode("iso-8859-1")).raiz[0][0].text == "inflación"
    utf8 = "<rss><channel><title>inflación</title></channel></rss>".encode()
    assert xml_seguro.parsear(utf8).raiz[0][0].text == "inflación"
    con_bom = b"\xef\xbb\xbf" + utf8
    assert xml_seguro.parsear(con_bom).raiz[0][0].text == "inflación"
    utf16 = '<?xml version="1.0" encoding="UTF-16"?><rss><channel><title>inflación</title></channel></rss>'
    assert xml_seguro.parsear(utf16.encode("utf-16")).raiz[0][0].text == "inflación"


def test_bytes_invalidos_sin_declaracion_son_error_y_no_se_adivina_la_codificacion():
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear("<rss><channel><title>inflación</title></channel></rss>".encode("iso-8859-1"))


@pytest.mark.parametrize("codificacion", ["cp037", "utf-7", "ebcdic-cp-us", "inventada"])
def test_codificaciones_fuera_de_la_lista_se_rechazan(codificacion):
    # EBCDIC y compañía esconderían un DOCTYPE de la búsqueda por bytes: solo se aceptan las compatibles con ASCII.
    doc = f'<?xml version="1.0" encoding="{codificacion}"?><rss><channel/></rss>'.encode("ascii")
    with pytest.raises(XmlRechazado, match="codificación"):
        xml_seguro.parsear(doc)


def test_expat_vieja_se_niega_a_analizar(monkeypatch):
    monkeypatch.setattr(xml_seguro, "_version_expat", lambda: (2, 5, 0))
    with pytest.raises(ExpatVieja) as exc:
        xml_seguro.parsear(RSS_MINIMO.encode())
    assert exc.value.codigo == "observatorio_expat_vieja"


def test_la_version_real_de_expat_cumple_el_minimo():
    assert xml_seguro._version_expat() >= xml_seguro.VERSION_EXPAT_MINIMA == (2, 6, 0)


def test_los_mensajes_de_error_no_llevan_contenido_del_documento():
    secreto = "CONTENIDO-SECRETO-DEL-FEED"
    with pytest.raises(XmlRechazado) as exc:
        xml_seguro.parsear(f"<rss><channel><title>{secreto}</rss>".encode())
    assert secreto not in str(exc.value)


# --- inversor7 A3/A4: instrucciones de procesamiento inofensivas y texto con aspecto de DOCTYPE dentro de datos ---

EIA_GRABADO = (
    '<?xml version="1.0" encoding="ISO-8859-1"?>\n'
    '<?xml-stylesheet type="text/xsl" href="https://www.eia.gov/rss/rss.xsl"?>\n'
    '<rss version="2.0"><channel><title>Today in Energy</title>'
    "<item><title>Producción de petróleo</title><link>https://www.eia.gov/todayinenergy/detail.php?id=1</link></item>"
    "</channel></rss>"
).encode("iso-8859-1")


def test_xml_stylesheet_y_codificacion_iso_8859_1_no_se_rechazan():
    """Respuesta grabada tipo EIA: el problema de BEA/EIA no estaba acá (ver informe de G22)."""
    arbol = xml_seguro.parsear(EIA_GRABADO)
    assert arbol.raiz.tag == "rss"
    assert arbol.raiz[0][1][0].text == "Producción de petróleo"


def test_xml_stylesheet_sin_prologo_y_con_comentarios_se_acepta():
    doc = b'<!-- hola --><?xml-stylesheet href="a.xsl"?><rss version="2.0"><channel><title>x</title></channel></rss>'
    assert xml_seguro.parsear(doc).raiz.tag == "rss"


@pytest.mark.parametrize(
    "documento",
    [
        pytest.param(
            b'<?xml version="1.0"?><?xml-stylesheet href="a.xsl"?><!DOCTYPE rss [<!ENTITY x "y">]><rss/>',
            id="doctype_despues_de_stylesheet",
        ),
        pytest.param(
            b'<?xml version="1.0"?><!-- c --><!DOCTYPE rss [<!ENTITY x "y">]><rss><channel/></rss>',
            id="doctype_despues_de_comentario",
        ),
        pytest.param(
            b'<?xml version="1.0"?><rss><channel><title><![CDATA[ x ]]></title></channel></rss><!ENTITY x "y">',
            id="entity_despues_de_cdata_cerrado",
        ),
        pytest.param(
            b'<?xml version="1.0"?><!-- <![CDATA[ --><!DOCTYPE rss [<!ENTITY x "y">]><rss><channel/></rss>',
            id="cdata_dentro_de_comentario_no_esconde_el_doctype",
        ),
        pytest.param(
            b'<?xml version="1.0"?><?pi <![CDATA[ ?><!DOCTYPE rss><rss><channel/></rss>',
            id="cdata_dentro_de_instruccion_no_esconde_el_doctype",
        ),
        pytest.param(
            b'<?xml version="1.0"?><rss><channel><title><![CDATA[ --> ]]></title></channel></rss><!DOCTYPE rss>',
            id="cierre_de_comentario_dentro_de_cdata_no_confunde",
        ),
    ],
)
def test_doctype_y_entidades_siguen_prohibidos_aun_con_instrucciones_comentarios_y_cdata_antes(documento):
    with pytest.raises(XmlRechazado, match="DOCTYPE|ENTITY"):
        xml_seguro.parsear(documento)


def test_texto_con_aspecto_de_doctype_dentro_de_cdata_o_comentario_es_dato_y_se_acepta():
    """Caso real de Infobae: `content:encoded` trae HTML incrustado con `<!DOCTYPE html>` dentro de un CDATA."""
    doc = (
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" '
        'xmlns:content="http://purl.org/rss/1.0/modules/content/">'
        "<channel><title>Medio</title><item><title>Nota</title>"
        "<content:encoded><![CDATA[<p>texto</p><!DOCTYPE html><html><body>x</body></html><!ENTITY y 'z'>]]>"
        "</content:encoded>"
        "<!-- <!DOCTYPE comentado> --></item></channel></rss>"
    ).encode("utf-8")
    arbol = xml_seguro.parsear(doc)
    contenido = next(e for e in arbol.raiz.iter() if xml_seguro.nombre_local(e.tag) == "encoded")
    assert "<!DOCTYPE html>" in (contenido.text or "")


def test_cdata_sin_cerrar_se_rechaza_por_mal_formado():
    with pytest.raises(XmlRechazado):
        xml_seguro.parsear(b"<rss><channel><title><![CDATA[ <!DOCTYPE x> </title></channel></rss>")
