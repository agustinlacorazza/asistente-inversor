"""G25 · B4: validación de tarifas leídas, vigencia y antigüedad (`g24_casos_economista.md` §3). Dominio puro, reloj
inyectado (fechas fijas). EJEMPLO INVENTADO: brokers y valores de prueba, no datos de mercado."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from inversor.dominio.costos.tarifa_modelos import (
    DerechoMercado,
    TarifaBroker,
    TarifaInstrumento,
    TramoVolumen,
    comision_menor_volumen,
)
from inversor.dominio.costos.tarifario_motor import (
    Candidata,
    elegir_vigente,
    procedencia_texto,
)
from inversor.dominio.costos.validar_tarifas import (
    RECHAZADA,
    RETENIDA_CAMBIO,
    RETENIDA_ESCALA,
    VALIDA,
    formatear_pct,
    normalizar_numero,
    validar,
)

D = Decimal


def _t(*, cedear="0.5", minimo=None, iva=None, der=None, derechos=None, lectura=date(2026, 12, 19), tramos=(), **kw):
    instr = [
        TarifaInstrumento(
            tipo="cedear",
            comision_pct=None if cedear is None else D(cedear),
            minimo_ars=None if minimo is None else D(minimo),
            incluye_iva=iva,
            incluye_derechos=der,
            tramos=tuple(tramos),
        )
    ]
    for extra in kw.pop("otros", ()):
        instr.append(extra)
    return TarifaBroker(
        broker="iol",
        url="https://iol.test/tarifas",
        descargado_en=f"{lectura.isoformat()}T10:00:00-03:00",
        fecha_lectura=lectura,
        instrumentos=tuple(instr),
        derechos_mercado=tuple(DerechoMercado(clase="cedear", pct=D(p), mas_iva=True) for p in (derechos or ())),
        **kw,
    )


# --- 3.1 rango 0 a 3 % --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("valor", "estado"),
    [("0.5", VALIDA), ("3", VALIDA), ("3.01", RECHAZADA), ("-0.1", RECHAZADA), ("0", VALIDA), ("50", RECHAZADA)],
)
def test_primera_lectura_rango_0_a_3(valor, estado):
    v = validar(_t(cedear=valor), None, nombre_broker="IOL")
    assert v.estado == estado
    assert v.se_usa is (estado == VALIDA)
    if estado == RECHAZADA:
        assert "fuera del rango" in (v.mensaje or "")


def test_cero_en_la_primera_lectura_se_usa_con_aviso_informativo():
    v = validar(_t(cedear="0"), None, nombre_broker="IOL")
    assert v.estado == VALIDA and v.se_usa
    assert [h.codigo for h in v.hallazgos] == ["comision_cero"] and v.mensaje is None


def test_minimo_negativo_se_rechaza():
    assert validar(_t(minimo="-1"), None).estado == RECHAZADA


def test_derechos_de_letras_0_001_son_validos():
    assert validar(_t(derechos=["0.001"]), None).estado == VALIDA


def test_derechos_fuera_de_rango_rechazan():
    assert validar(_t(derechos=["3.5"]), None).estado == RECHAZADA


@pytest.mark.parametrize("crudo", [None, "", "s/d", "S/D", float("nan"), float("inf"), "abc", True])
def test_dato_faltante_no_es_cero(crudo):
    assert normalizar_numero(crudo) is None


@pytest.mark.parametrize(
    ("crudo", "esperado"), [("0,5 %", D("0.5")), ("0.50", D("0.50")), (0.5, D("0.5")), ("3 %", D(3))]
)
def test_normaliza_coma_decimal_y_simbolo(crudo, esperado):
    assert normalizar_numero(crudo) == esperado


def test_guarda_de_escala_retiene_una_comision_menor_a_0_01():
    v = validar(_t(cedear="0.005"), None, nombre_broker="IOL")
    assert v.estado == RETENIDA_ESCALA and not v.se_usa
    assert "error de escala" in (v.mensaje or "")


def test_la_guarda_de_escala_no_aplica_a_los_derechos():
    assert validar(_t(derechos=["0.001"]), None).estado == VALIDA


# --- 3.2 cambio de más de 50 % contra la anterior aceptada ------------------------------------------------------------


@pytest.mark.parametrize(
    ("nueva", "estado"),
    [("0.55", VALIDA), ("0.75", VALIDA), ("0.76", RETENIDA_CAMBIO), ("0.20", RETENIDA_CAMBIO), ("0", RETENIDA_CAMBIO)],
)
def test_cambio_contra_la_anterior(nueva, estado):
    v = validar(_t(cedear=nueva), _t(cedear="0.5"), nombre_broker="IOL")
    assert v.estado == estado


def test_el_aviso_es_una_frase_clara():
    v = validar(_t(cedear="0.76"), _t(cedear="0.5"), nombre_broker="IOL")
    assert v.mensaje == "IOL cambió la comisión de CEDEAR de 0,50 % a 0,76 %: no la usamos hasta que la confirmes."


def test_de_cero_a_algo_es_cambio_grande_y_cero_a_cero_no():
    assert validar(_t(cedear="0.30"), _t(cedear="0")).estado == RETENIDA_CAMBIO
    assert validar(_t(cedear="0"), _t(cedear="0")).estado == VALIDA


def test_derechos_50_exacto_se_usa_y_60_se_retiene():
    assert validar(_t(derechos=["0.0015"]), _t(derechos=["0.001"])).estado == VALIDA
    assert validar(_t(derechos=["0.0016"]), _t(derechos=["0.001"])).estado == RETENIDA_CAMBIO


@pytest.mark.parametrize(("antes", "ahora"), [(False, True), (True, False)])
def test_un_cambio_de_bandera_de_iva_o_derechos_cuenta_como_cambio_grande(antes, ahora):
    assert validar(_t(iva=ahora), _t(iva=antes)).estado == RETENIDA_CAMBIO
    assert validar(_t(der=ahora), _t(der=antes)).estado == RETENIDA_CAMBIO


def test_pasar_de_bandera_desconocida_a_conocida_no_es_un_cambio_grande():
    assert validar(_t(iva=False), _t(iva=None)).estado == VALIDA


def test_lo_que_antes_estaba_y_ahora_desaparece_se_retiene():
    otro = TarifaInstrumento(tipo="letras", comision_pct=D("0.2"))
    anterior = _t(otros=[otro])
    v = validar(_t(), anterior, nombre_broker="IOL")
    assert v.estado == RETENIDA_CAMBIO and "ya no informa la comisión de letras" in (v.mensaje or "")


def test_una_clase_nueva_se_acepta():
    otro = TarifaInstrumento(tipo="letras", comision_pct=D("0.2"))
    assert validar(_t(otros=[otro]), _t()).estado == VALIDA


def test_con_tramos_se_compara_el_de_menor_volumen_sin_importar_el_orden():
    t1 = TramoVolumen(desde=D(0), hasta=D(5_000_000), comision_pct=D("0.5"))
    t2 = TramoVolumen(desde=D(5_000_000), comision_pct=D("0.3"))
    anterior = _t(tramos=[t1, t2], cedear="0.5")
    assert validar(_t(tramos=[t2, t1], cedear=None), anterior).estado == VALIDA
    # si el de menor volumen bajara a 0,20 % se retiene aunque el de mayor volumen no cambie
    t1b = TramoVolumen(desde=D(0), hasta=D(5_000_000), comision_pct=D("0.2"))
    assert validar(_t(tramos=[t1b, t2], cedear=None), anterior).estado == RETENIDA_CAMBIO


def test_comision_menor_volumen_casos():
    a = TramoVolumen(desde=D(0), comision_pct=D("0.5"))
    b = TramoVolumen(desde=None, comision_pct=D("0.3"))
    c = TramoVolumen(desde=D(10), comision_pct=D("0.1"))
    assert comision_menor_volumen([a, b, c])[0] == D("0.5")  # el que arranca en 0 es el menor aunque otros no digan
    assert comision_menor_volumen([b, c])[0] is None  # sin desde no se adivina
    assert comision_menor_volumen([c, TramoVolumen(desde=D(5), comision_pct=D("0.4"))])[0] == D("0.4")
    assert comision_menor_volumen([], D("0.7"))[0] == D("0.7")


def test_redondeo_de_frases():
    assert [formatear_pct(D(x)) for x in ("0.5", "0.001", "3", "0.76")] == ["0,50", "0,001", "3,00", "0,76"]


# --- 3.3 vigencia y antigüedad ----------------------------------------------------------------------------------------

HOY = date(2026, 12, 19)


def _c(i, lectura, vigente_desde=None):
    return Candidata(i, _t(lectura=lectura, vigente_desde=vigente_desde))


def test_leida_hoy_se_usa_y_dice_hoy():
    v = elegir_vigente([_c(5, HOY)], HOY)
    assert v.estado == "usada" and v.dias == 0
    assert procedencia_texto("IOL", HOY, HOY) == "tarifario de IOL, hoy"


def test_leida_hace_3_dias_dice_su_fecha():
    v = elegir_vigente([_c(5, date(2026, 12, 16))], HOY)
    assert v.estado == "usada" and v.dias == 3
    assert procedencia_texto("IOL", date(2026, 12, 16), HOY) == "tarifario de IOL al 16/12/2026"


def test_mas_de_30_dias_avisa_que_puede_haber_cambiado():
    v = elegir_vigente([_c(5, date(2026, 11, 14))], HOY)
    assert v.estado == "vieja" and v.tarifa is not None and v.dias == 35
    assert procedencia_texto("IOL", date(2026, 11, 14), HOY) == (
        "tarifario de IOL al 14/11/2026 (hace 35 días: puede haber cambiado)"
    )


def test_el_dia_30_todavia_no_es_vieja_y_el_180_todavia_se_usa():
    assert elegir_vigente([_c(1, date(2026, 11, 19))], HOY).estado == "usada"
    assert elegir_vigente([_c(1, date(2026, 6, 22))], HOY).dias == 180
    assert elegir_vigente([_c(1, date(2026, 6, 22))], HOY).tarifa is not None


def test_mas_de_180_dias_no_se_usa():
    v = elegir_vigente([_c(5, date(2026, 5, 19))], HOY)
    assert v.estado == "vencida" and v.tarifa is None
    assert v.motivo == "tarifa de hace 7 meses, volvé a bajarla"


def test_vigencia_futura_no_se_usa_todavia_y_sigue_la_anterior():
    futura = _c(7, HOY, vigente_desde=date(2027, 1, 1))
    anterior = _c(3, date(2026, 12, 10))
    v = elegir_vigente([futura, anterior], HOY)
    assert v.fila_id == 3 and v.vigencia_futura == date(2027, 1, 1)
    assert elegir_vigente([futura, anterior], date(2027, 1, 1)).fila_id == 7


def test_vigencia_publicada_no_reemplaza_a_la_fecha_de_lectura():
    v = elegir_vigente([_c(5, HOY, vigente_desde=date(2026, 7, 1))], HOY)
    assert v.tarifa.vigente_desde == date(2026, 7, 1) and v.tarifa.fecha_lectura == HOY


def test_sin_nada_guardado_es_sin_lectura_y_no_inventa():
    v = elegir_vigente([], HOY)
    assert v.estado == "sin_lectura" and v.tarifa is None
