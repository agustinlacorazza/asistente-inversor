"""Extractores de tarifarios (G25, B1) con respuestas grabadas SINTÉTICAS («ejemplo inventado»), sin red.

Los fragmentos tienen la estructura que describe `inversor7` H5 con los valores leídos el 19/12/2026; la estructura real
de las páginas no se conoce: hay que confirmarla en la primera corrida real (patrón V5-80/V5-81)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import httpx2
import pytest
from inversor.adaptadores.fuentes import tarifarios
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.tarifarios_html import aplanar, tramos_de_linea
from inversor.dominio.costos.tarifario_motor import filas_para_motor
from inversor.nucleo.fechas import ZONA

AHORA = datetime(2026, 12, 19, 10, 0, tzinfo=ZONA)

IOL = """<!DOCTYPE html><html><head><title>Tarifas</title><script>var tarifa = "9,9 %";</script></head><body>
<h2>Comisiones por operación</h2>
<table>
<tr><th>Instrumento</th><th>Comisión</th></tr>
<tr><td>Acciones, Bonos, CEDEARs, Obligaciones Negociables y ETF</td>
    <td>0,5 % (hasta $ 7,5 M/mes), 0,3 %, 0,1 %</td></tr>
<tr><td>Letras del Tesoro</td><td>0,20 % (hasta $ 7,5 M/mes), 0,15 %, 0,10 %</td></tr>
</table>
<h3>Derechos de mercado</h3>
<ul><li>Acciones y CEDEARs: 0,05 % + IVA</li><li>Bonos: 0,01 % + IVA</li><li>Letras: 0,001 % + IVA</li></ul>
<p>Caución colocadora: 0,15 % mensual</p>
</body></html>"""

PPI = """<html><body><h1>Comisiones</h1>
<p>Aranceles vigentes desde el 1ro de Julio de 2026</p>
<table>
<tr><td>Acciones y CEDEARs</td><td>0,6 % + IVA</td></tr>
<tr><td>Títulos públicos</td><td>0,60 %</td></tr>
<tr><td>Obligaciones negociables</td><td>0,60 %</td></tr>
<tr><td>Letras en pesos</td><td>0,20 %</td></tr>
<tr><td>Caución colocadora</td><td>2 % + IVA anual</td></tr>
<tr><td>Custodia</td><td>Sin cargo</td></tr>
</table></body></html>"""

BULL = """<html><body><h1>Aranceles</h1>
<p>Valores orientativos. Sin IVA ni derechos de mercado.</p>
<table><tr><td>Acciones, CEDEARs, Bonos y ON</td><td>0,5 %</td></tr>
<tr><td>Letras</td><td>0,25 %</td></tr></table></body></html>"""

SIN_ESTRUCTURA = "<html><body><div id='app'></div><p>Cargando…</p><script>render()</script></body></html>"


def _t(broker: str, html: str):
    return tarifarios.tarifa_desde_html(tarifarios.FUENTES[broker], html, ahora=AHORA)


def test_aplanar_ignora_scripts_y_une_celdas_de_la_fila():
    lineas = [ln.texto for ln in aplanar(IOL)]
    assert not any("9,9" in x for x in lineas)
    assert any(x.startswith("Letras del Tesoro | 0,20 %") for x in lineas)


def test_tramos_de_linea_asigna_el_volumen_al_porcentaje_mas_cercano():
    a = tramos_de_linea("X | 0,5 % (hasta $ 7,5 M/mes), 0,3 %, 0,1 %")
    assert [(t.comision_pct, t.desde, t.hasta) for _, t in a] == [
        (Decimal("0.5"), Decimal(0), Decimal(7_500_000)),
        (Decimal("0.3"), None, None),
        (Decimal("0.1"), None, None),
    ]
    b = tramos_de_linea("Hasta $ 7.500.000: 0,5 %; más de $ 7.500.000: 0,3 %")
    assert [(t.comision_pct, t.desde, t.hasta) for _, t in b] == [
        (Decimal("0.5"), Decimal(0), Decimal(7_500_000)),
        (Decimal("0.3"), Decimal(7_500_000), None),
    ]


def test_iol_comisiones_por_tipo_con_tramo_de_menor_volumen():
    t = _t("iol", IOL)
    assert t.estado == "ok" and t.broker == "iol" and t.fecha_lectura == date(2026, 12, 19)
    assert t.descargado_en == "2026-12-19T10:00:00-03:00"
    assert t.hash_fragmento and len(t.hash_fragmento) == 64
    for tipo in ("acciones", "bonos", "cedear", "on", "etf"):
        assert t.instrumento(tipo).comision_pct == Decimal("0.5"), tipo
    acciones = t.instrumento("acciones")
    assert [x.comision_pct for x in acciones.tramos] == [Decimal("0.5"), Decimal("0.3"), Decimal("0.1")]
    assert "primer tramo" in (acciones.nota or "")
    assert t.instrumento("letras").comision_pct == Decimal("0.20")
    assert acciones.incluye_iva is None and acciones.incluye_derechos is None  # la página no lo dice: no se inventa


def test_iol_derechos_de_mercado_y_caucion():
    t = _t("iol", IOL)
    d = {x.clase: x for x in t.derechos_mercado}
    assert {k: v.pct for k, v in d.items()} == {
        "acciones_ar": Decimal("0.05"),
        "cedear": Decimal("0.05"),
        "bonos": Decimal("0.01"),
        "letras": Decimal("0.001"),
    }
    assert all(v.mas_iva is True for v in d.values())
    c = t.instrumento("caucion_colocadora")
    assert c.comision_pct == Decimal("0.15") and c.periodicidad == "mensual"


def test_iol_filas_para_el_motor_usan_tramos_y_no_emiten_la_caucion_mensual():
    filas = filas_para_motor(_t("iol", IOL))
    por = {(f["clase"], f["campo"]): f for f in filas}
    # Los tramos sin volumen identificable no viajan: solo el de menor volumen («hasta $ 7,5 M»), el que usa el motor.
    assert por[("cedear", "comision_tramos")]["valor"] == [{"desde": "0", "comision_pct": "0.5"}]
    assert por[("letras", "comision_tramos")]["valor"] == [{"desde": "0", "comision_pct": "0.20"}]
    assert por[("bonos", "comision_tramos")]["fecha"] == "2026-12-19"
    assert ("caucion", "comision_pct_anual") not in por  # 0,15 % mensual no se convierte a anual
    assert not any(c in ("on", "etf") for c, _ in por)  # el motor no tiene clase propia para ON ni ETF


def test_ppi_con_iva_vigencia_y_caucion_anual():
    t = _t("ppi", PPI)
    assert t.vigente_desde == date(2026, 7, 1)
    assert t.instrumento("acciones").comision_pct == Decimal("0.6") and t.instrumento("acciones").incluye_iva is False
    assert t.instrumento("cedear").incluye_iva is False
    assert t.instrumento("bonos").comision_pct == Decimal("0.60") and t.instrumento("bonos").incluye_iva is None
    assert t.instrumento("letras").comision_pct == Decimal("0.20")
    c = t.instrumento("caucion_colocadora")
    assert c.comision_pct == Decimal("2") and c.periodicidad == "anual" and c.incluye_iva is False
    assert t.derechos_mercado == ()
    filas = {(f["clase"], f["campo"]): f["valor"] for f in filas_para_motor(t)}
    assert filas[("caucion", "comision_pct_anual")] == "2"
    assert filas[("cedear", "incluye_iva")] is False


def test_bull_es_orientativo_y_no_declara_que_incluye():
    t = _t("bull", BULL)
    assert t.orientativo is True
    assert t.instrumento("cedear").comision_pct == Decimal("0.5")
    assert t.instrumento("letras").comision_pct == Decimal("0.25")
    assert t.instrumento("bonos").incluye_iva is None and t.instrumento("bonos").incluye_derechos is None


def test_html_sin_la_estructura_esperada_es_sin_dato_con_motivo():
    for broker in ("iol", "ppi", "bull"):
        t = _t(broker, SIN_ESTRUCTURA)
        assert t.estado == "sin_dato" and t.instrumentos == () and t.hash_fragmento is None
        assert "estructura esperada" in (t.motivo or "")
        assert filas_para_motor(t) == []


def test_valores_distintos_sin_tramo_identificable_no_inventan_un_valor():
    html = "<table><tr><td>Acciones</td><td>0,5 %</td></tr><tr><td>Acciones</td><td>0,3 %</td></tr></table>"
    t = _t("iol", html)
    assert t.instrumento("acciones").comision_pct is None
    assert "tramo de menor volumen" in t.instrumento("acciones").nota
    assert t.estado == "sin_dato" or filas_para_motor(t) == []


def test_tramos_sin_volumen_ni_hasta_no_se_adivinan():
    t = _t("iol", "<p>Acciones: 0,5 %, 0,3 %, 0,1 %</p>")
    assert t.estado == "sin_dato" or t.instrumento("acciones").comision_pct is None


def test_mismo_fragmento_misma_huella_aunque_cambie_el_resto_de_la_pagina():
    otra = IOL.replace("<title>Tarifas</title>", "<title>Tarifas hoy</title>").replace(
        "<h2>", "<div>Publicidad 123</div><h2>"
    )
    assert _t("iol", IOL).hash_fragmento == _t("iol", otra).hash_fragmento
    assert _t("iol", IOL).hash_fragmento != _t("iol", IOL.replace("0,3 %", "0,4 %")).hash_fragmento


def test_brokers_sin_lectura_quedan_sin_dato_con_su_motivo_y_sin_red():
    class SinRed:
        def solicitar_bytes(self, *a, **k):  # pragma: no cover - no debe llamarse
            raise AssertionError("no se descarga")

    for broker, palabra in (("balanz", "JavaScript"), ("cocos", "403"), ("ieb", "PDF")):
        t = tarifarios.leer_tarifa(broker, SinRed())  # type: ignore[arg-type]
        assert t.estado == "sin_dato" and palabra in (t.motivo or "")
        assert tarifarios.motivo_no_legible(broker) == t.motivo
    assert tarifarios.ids_legibles() == ("iol", "ppi", "bull")


def _cliente(handler) -> ClienteHttp:
    return ClienteHttp(transport=httpx2.MockTransport(handler), espera_base=0.0)


def _servidor(html: str, *, estado: int = 200, robots: str = ""):
    def _h(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/robots.txt":
            return httpx2.Response(200, headers={"Content-Type": "text/plain"}, text=robots)
        return httpx2.Response(estado, headers={"Content-Type": "text/html; charset=utf-8"}, content=html.encode())

    return _h


def test_leer_tarifa_descarga_con_el_cliente_comun_y_extrae():
    with _cliente(_servidor(IOL)) as cli:
        t = tarifarios.leer_tarifa("iol", cli)
    assert t.estado == "ok" and t.url == "https://www.invertironline.com/tarifas"
    assert t.instrumento("cedear").comision_pct == Decimal("0.5")


def test_leer_tarifa_http_caido_no_lanza_y_dice_el_motivo():
    with _cliente(_servidor("", estado=503)) as cli:
        t = tarifarios.leer_tarifa("ppi", cli)
    assert t.estado == "error" and "PPI" in (t.motivo or "")


def test_leer_tarifa_respeta_robots_txt():
    with _cliente(_servidor(IOL, robots="User-agent: *\nDisallow: /tarifas")) as cli:
        t = tarifarios.leer_tarifa("iol", cli)
    assert t.estado == "sin_dato" and "robots" in (t.motivo or "").lower()


def test_leer_tarifa_no_acepta_otro_tipo_de_contenido():
    def _h(req):
        if req.url.path == "/robots.txt":
            return httpx2.Response(404)
        return httpx2.Response(200, headers={"Content-Type": "application/pdf"}, content=b"%PDF")

    with _cliente(_h) as cli:
        t = tarifarios.leer_tarifa("bull", cli)
    assert t.estado == "error"


@pytest.mark.parametrize("broker", ["iol", "ppi", "bull"])
def test_las_direcciones_son_https_y_las_del_diseno(broker):
    assert tarifarios.FUENTES[broker].url.startswith("https://")


# --- B1 (revisión del Economista de G25): las negaciones se evalúan primero, con límites de palabra ------------

FRASES_IVA = [
    ("Comisión 0,5 % no incluye IVA", False),
    ("Comisión 0,5 % (No incluye IVA)", False),
    ("los aranceles no incluyen IVA", False),
    ("No incluye IVA ni derechos", False),
    ("0,5 % sin IVA", False),
    ("0,5 % + IVA", False),
    ("0,5 % más IVA", False),
    ("0,5 % IVA no incluido", False),
    ("0,5 % IVA incluido", True),
    ("0,5 % incluye IVA", True),
    ("0,5 % con IVA incluido", True),
    ("0,5 % demás IVA", None),
    ("0,5 % además IVA", None),
    ("0,5 % basin IVA", None),
    ("0,5 %", None),
]

FRASES_DERECHOS = [
    ("Comisión 0,5 % (no incluye derechos de mercado)", False),
    ("No incluye IVA ni derechos", False),
    ("0,5 % sin derechos de mercado", False),
    ("0,5 % + derechos", False),
    ("0,5 % derechos no incluidos", False),
    ("0,5 % incluye derechos de mercado", True),
    ("0,5 % derechos incluidos", True),
    ("0,5 % demás derechos", None),
    ("0,5 % basin derechos", None),
    ("0,5 %", None),
]


@pytest.mark.parametrize(("texto", "esperado"), FRASES_IVA)
def test_bandera_iva_no_lee_una_negacion_como_incluido(texto, esperado):
    from inversor.adaptadores.fuentes.tarifarios_html import _bandera_iva

    assert _bandera_iva(texto) is esperado


@pytest.mark.parametrize(("texto", "esperado"), FRASES_DERECHOS)
def test_bandera_derechos_no_lee_una_negacion_como_incluido(texto, esperado):
    from inversor.adaptadores.fuentes.tarifarios_html import _bandera_derechos

    assert _bandera_derechos(texto) is esperado


def test_una_pagina_que_dice_no_incluye_iva_ni_derechos_no_baja_el_costo():
    html = (
        "<table><tr><td>Acciones y CEDEARs</td><td>0,5 % (no incluye IVA ni derechos de mercado)</td></tr>"
        "<tr><td>Letras</td><td>0,20 % no incluye IVA</td></tr></table>"
    )
    t = _t("ppi", html)
    for tipo in ("cedear", "acciones", "letras"):
        i = t.instrumento(tipo)
        assert i.incluye_iva is False, tipo
    assert t.instrumento("cedear").incluye_derechos is False
    assert t.instrumento("letras").incluye_derechos is None
    filas = {(f["clase"], f["campo"]): f["valor"] for f in filas_para_motor(t)}
    assert filas[("cedear", "incluye_iva")] is False and filas[("cedear", "incluye_derechos")] is False


def test_el_iva_de_los_derechos_de_iol_no_se_invierte_con_no_incluye_iva():
    html = (
        "<table><tr><td>Letras</td><td>0,20 %</td></tr></table>"
        "<h3>Derechos de mercado</h3><ul><li>Acciones y CEDEARs: 0,05 % (no incluye IVA)</li></ul>"
    )
    t = _t("iol", html)
    assert t.derechos_mercado and all(d.mas_iva is True for d in t.derechos_mercado)
