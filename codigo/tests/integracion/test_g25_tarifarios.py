"""G25 (B2 a B5, OG-5): tarifarios guardados append-only, validados, entregados al motor y a la corrida.

Respuestas grabadas SINTÉTICAS («ejemplo inventado»), sin red y sin datos de la persona. La estructura real de las
páginas hay que confirmarla en la primera corrida real."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
import time_machine
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.fuentes import tarifarios
from inversor.aplicacion import tarifarios as app
from inversor.aplicacion.contexto_decision import construir_contexto_decision
from inversor.config.carga import config
from inversor.dominio.cartera.compras_multibroker import compras_multibroker
from inversor.dominio.costos.calculo import costo_operacion
from inversor.dominio.costos.comparar_brokers import (
    comparar_brokers,
    inciertos_que_podrian_ganar,
    normalizar_seleccion,
)
from inversor.nucleo.fechas import ZONA

from tests.contratos.tarifarios.test_extractores import BULL, IOL, PPI, SIN_ESTRUCTURA

DIA = datetime(2026, 12, 19, 10, 0, tzinfo=ZONA)


def _lector(paginas: dict[str, str | Exception], dia: datetime = DIA):
    def leer(broker: str):
        pagina = paginas.get(broker)
        fuente = tarifarios.FUENTES[broker]
        if isinstance(pagina, Exception):
            return tarifarios._fallo(fuente, dia, "error", f"No se pudo bajar la página de {fuente.nombre}: {pagina}")
        assert pagina is not None, broker
        return tarifarios.tarifa_desde_html(fuente, pagina, ahora=dia)

    return leer


@pytest.fixture()
def repo(tmp_path: Path):
    r = RepositorioSQLite.abrir(tmp_path / "t.db")
    yield r
    r.cerrar()


def test_migracion_25_es_append_only(repo):
    assert repo.version_esquema() == 25
    app.actualizar_tarifas(repo, _lector({"iol": IOL}), ["iol"])
    with pytest.raises(sqlite3.DatabaseError):
        repo.conexion.execute("UPDATE tarifas_broker SET broker='x'")
    with pytest.raises(sqlite3.DatabaseError):
        repo.conexion.execute("DELETE FROM tarifas_broker")


def test_una_fila_por_lectura_y_la_fecha_es_la_de_la_ultima_lectura(repo):
    leer = _lector({"iol": IOL})
    app.actualizar_tarifas(repo, leer, ["iol"])
    app.actualizar_tarifas(repo, _lector({"iol": IOL}, DIA.replace(day=21)), ["iol"])
    filas = repo.listar_lecturas_tarifas("iol")
    assert len(filas) == 2 and filas[0]["hash_fragmento"] == filas[1]["hash_fragmento"]
    assert filas[0]["fecha_lectura"] == "2026-12-21" and filas[0]["descargado_en"].endswith("-03:00")
    assert repo.ultima_tarifa_aceptada("iol", "estandar")["fecha_lectura"] == "2026-12-21"


def test_un_cambio_de_mas_de_50_se_guarda_pero_no_se_usa_y_se_confirma_con_una_fila_nueva(repo):
    app.actualizar_tarifas(repo, _lector({"ppi": PPI}), ["ppi"])
    caro = PPI.replace("0,6 % + IVA", "0,95 % + IVA")  # +58 % en acciones y CEDEAR
    res = app.actualizar_tarifas(repo, _lector({"ppi": caro}, DIA.replace(day=20)), ["ppi"])
    assert res[0]["validacion"] == "retenida_cambio" and res[0]["se_usa"] is False
    assert "no la usamos hasta que la confirmes" in res[0]["mensaje"]
    # se usa la anterior
    filas, resumen, _ = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 20))
    cedear = next(f for f in filas if f["broker"] == "ppi" and f["clase"] == "cedear" and f["campo"] == "comision_pct")
    assert cedear["valor"] == "0.6" and cedear["fecha"] == "2026-12-19"
    assert resumen["ppi"]["retenida"] is True and any("0,60 % a 0,95 %" in a for a in resumen["ppi"]["avisos"])
    # el mismo valor al día siguiente no duplica avisos ni se usa
    app.actualizar_tarifas(repo, _lector({"ppi": caro}, DIA.replace(day=21)), ["ppi"])
    est = app.estado_tarifarios(repo, hoy=date(2026, 12, 21))
    ppi = next(b for b in est["brokers"] if b["broker"] == "ppi")
    assert sum("0,95 %" in a for a in ppi["avisos"]) == 1
    # confirmar agrega una fila y desde ahí se usa la nueva
    n = len(repo.listar_lecturas_tarifas("ppi"))
    assert app.confirmar_tarifa(repo, "ppi") is not None
    assert len(repo.listar_lecturas_tarifas("ppi")) == n + 1
    filas, resumen, _ = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 21))
    cedear = next(f for f in filas if f["broker"] == "ppi" and f["clase"] == "cedear" and f["campo"] == "comision_pct")
    assert cedear["valor"] == "0.95"
    assert resumen["ppi"]["retenida"] is False
    assert app.confirmar_tarifa(repo, "ppi") is None  # nada más para confirmar


def test_html_sin_estructura_se_guarda_como_sin_dato_y_no_pisa_la_tarifa_buena(repo):
    app.actualizar_tarifas(repo, _lector({"iol": IOL}), ["iol"])
    res = app.actualizar_tarifas(repo, _lector({"iol": SIN_ESTRUCTURA}, DIA.replace(day=20)), ["iol"])
    assert res[0]["lectura"] == "sin_dato" and res[0]["validacion"] == "sin_dato"
    est = app.estado_tarifarios(repo, hoy=date(2026, 12, 20))
    iol = next(b for b in est["brokers"] if b["broker"] == "iol")
    assert iol["estado"] == "usada" and iol["tarifa"]["fecha_lectura"] == "2026-12-19"
    assert any("falló" in a and "19/12/2026" in a for a in iol["avisos"])


def test_tarifario_caido_usa_el_ultimo_guardado_con_su_fecha_y_no_lanza(repo):
    app.actualizar_tarifas(repo, _lector({"bull": BULL}), ["bull"])
    res = app.actualizar_tarifas(repo, _lector({"bull": ConnectionError("sin red")}, DIA.replace(day=22)), ["bull"])
    assert res[0]["lectura"] == "error"
    est = app.estado_tarifarios(repo, hoy=date(2026, 12, 22))
    bull = next(b for b in est["brokers"] if b["broker"] == "bull")
    assert bull["tarifa"]["procedencia"] == "tarifario de Bull Market Brokers al 19/12/2026"
    assert bull["tarifa"]["orientativo"] is True and any("orientativ" in a for a in bull["avisos"])


def test_un_leer_que_lanza_no_detiene_a_los_demas(repo):
    def leer(broker):
        if broker == "iol":
            raise RuntimeError("explotó")
        return _lector({"ppi": PPI})(broker)

    res = app.actualizar_tarifas(repo, leer, ["iol", "ppi"])
    assert [r["lectura"] for r in res] == ["error", "ok"]


def test_mas_de_180_dias_no_se_usa_ni_va_al_motor(repo):
    app.actualizar_tarifas(repo, _lector({"iol": IOL}), ["iol"])
    filas, resumen, _ = app.tarifario_para_contexto(repo, hoy=date(2027, 7, 19))
    assert filas == []
    assert resumen["iol"]["estado"] == "vencida" and "volvé a bajarla" in " ".join(resumen["iol"]["avisos"])


def test_vigencia_futura_se_guarda_pero_no_se_usa_todavia(repo):
    futuro = PPI.replace("1ro de Julio de 2026", "1ro de Enero de 2027")
    app.actualizar_tarifas(repo, _lector({"ppi": PPI}), ["ppi"])
    app.actualizar_tarifas(repo, _lector({"ppi": futuro}, DIA.replace(day=20)), ["ppi"])
    filas, resumen, _ = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 20))
    assert {f["fecha"] for f in filas if f["broker"] == "ppi"} == {"2026-12-19"}
    assert any("rige desde el 01/01/2027" in a for a in resumen["ppi"]["avisos"])


# --- B5 + OG-5: lo que recibe el motor ----------------------------------------------------------------------------


def _sembrar(repo):
    app.actualizar_tarifas(repo, _lector({"iol": IOL, "ppi": PPI, "bull": BULL}), ["iol", "ppi", "bull"])


def test_derechos_de_iol_entran_al_catalogo_como_supuesto_declarado(repo):
    _sembrar(repo)
    cat0 = config("comisiones")
    assert cat0["mercado"]["derechos"]["cedear"]["pct"] is None  # el archivo sigue en null
    _, _, cat = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 19), catalogo=cat0)
    der = cat["mercado"]["derechos"]
    assert (der["cedear"]["pct"], der["bonos"]["pct"], der["letras"]["pct"]) == ("0.05", "0.01", "0.001")
    assert der["cedear"]["supuesto"] is True and der["cedear"]["fuente"] == "tarifario_derechos_supuesto"
    assert cat["mercado"]["iva_sobre_derechos"]["valor"] is True
    assert cat["fuentes"]["tarifario_derechos_supuesto"]["titulo"] == (
        "Tarifario de InvertirOnline al 19/12/2026 (no pudimos leer la cifra en BYMA; supuesto declarado)"
    )
    assert cat0["mercado"]["derechos"]["cedear"]["pct"] is None  # no se mutó el original


def test_si_comisiones_json_trae_una_cifra_propia_de_derechos_manda_esa(repo):
    _sembrar(repo)
    cat0 = config("comisiones")
    cat0["mercado"]["derechos"]["cedear"]["pct"] = "0.07"
    _, _, cat = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 19), catalogo=cat0)
    assert cat["mercado"]["derechos"]["cedear"]["pct"] == "0.07"
    assert "supuesto" not in cat["mercado"]["derechos"]["cedear"]


def test_sin_tarifa_de_iol_no_hay_derechos_supuestos(repo):
    cat0 = config("comisiones")
    _, _, cat = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 19), catalogo=cat0)
    assert cat["mercado"]["derechos"]["cedear"]["pct"] is None


ITEMS = [
    {"ticker": "SPY", "lado": "compra", "monto": "400000.00"},
    {"ticker": "LT03", "lado": "compra", "monto": "200000.00"},
    {"ticker": "XB01", "lado": "compra", "monto": "100000.00"},
]
CLASE = {"SPY": "cedear", "LT03": "letras", "XB01": "bonos"}


def _comparar(repo, ids, *, con_derechos=True, principal=None):
    filas, _, cat = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 19))
    if not con_derechos:
        cat = config("comisiones")
    return comparar_brokers(
        ITEMS,
        CLASE,
        1_000_000,
        normalizar_seleccion(ids, list(cat["brokers"])),
        principal=principal,
        planes={},
        catalogo=cat,
        comisiones_propias=(),
        tarifario=filas,
    )


def test_costo_estimado_deja_de_decir_sin_dato_para_iol_ppi_y_bull(repo):
    _sembrar(repo)
    # antes de OG-5 (derechos en null): ningún broker declara incluir derechos, así que todos son «s/d»
    sin = _comparar(repo, ["iol", "ppi", "bull"], con_derechos=False)
    assert sin["broker_elegido"] is None and sin["modo"] == "ninguno"
    res = _comparar(repo, ["iol", "ppi", "bull"])
    por = {c["broker"]: c for c in res["costos_por_broker"]}
    assert all(por[b]["total_ars"] is not None for b in ("iol", "ppi", "bull")), por
    assert res["modo"] == "conviene" and res["broker_elegido"] in ("iol", "bull")
    # todo costo que depende de los derechos supuestos o de banderas sin declarar sale «estimado»
    assert all(por[b]["incierto"] for b in ("iol", "ppi", "bull"))
    # procedencia visible por broker y fecha
    assert por["iol"]["procedencia"] == "tarifario" and por["iol"]["procedencia_texto"] == (
        "Tarifario de InvertirOnline al 19/12/2026"
    )
    # con «todos», los otros tres siguen «s/d» con su motivo y no ganan
    todos = _comparar(repo, [])
    por = {c["broker"]: c for c in todos["costos_por_broker"]}
    assert all(por[b]["total_ars"] is None and por[b]["motivo_sd"] for b in ("balanz", "cocos", "ieb"))
    assert todos["broker_elegido"] == res["broker_elegido"] and set(todos["sin_dato"]) == {"balanz", "cocos", "ieb"}


def test_iol_le_gana_a_bull_por_las_letras_y_bull_a_ppi(repo):
    _sembrar(repo)
    res = _comparar(repo, ["bull", "iol", "ppi"])
    por = {c["broker"]: c["total_ars"] for c in res["costos_por_broker"]}
    # IOL: acciones/CEDEAR/bonos 0,5 % y letras 0,20 %; Bull: 0,5 % y letras 0,25 %: IOL es más barato por las letras
    assert Decimal(por["iol"]) < Decimal(por["bull"]) < Decimal(por["ppi"])
    assert res["broker_elegido"] == "iol"


def test_un_broker_que_incluye_derechos_no_gana_por_defecto_con_derechos_supuestos(repo):
    """C-2 / OG-5: con los derechos en null solo gana el que dice «incluye derechos»; con el supuesto compiten igual."""
    _sembrar(repo)
    filas, _, cat = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 19))
    caro_pero_incluye = [
        {"broker": "ieb", "plan": "estandar", "clase": c, "campo": k, "valor": v, "desde": "2026-12-01"}
        for c in ("cedear", "letras", "bonos")
        for k, v in (("comision_pct", "0.60"), ("incluye_derechos", True), ("incluye_iva", False))
    ]
    sin_der = config("comisiones")
    r0 = comparar_brokers(
        ITEMS,
        CLASE,
        1_000_000,
        normalizar_seleccion(["iol", "ieb"], list(sin_der["brokers"])),
        principal=None,
        planes={},
        catalogo=sin_der,
        comisiones_propias=caro_pero_incluye,
        tarifario=filas,
    )
    assert r0["broker_elegido"] == "ieb"  # falso positivo: gana porque es el único con costo
    r1 = comparar_brokers(
        ITEMS,
        CLASE,
        1_000_000,
        normalizar_seleccion(["iol", "ieb"], list(cat["brokers"])),
        principal=None,
        planes={},
        catalogo=cat,
        comisiones_propias=caro_pero_incluye,
        tarifario=filas,
    )
    assert r1["broker_elegido"] == "iol"


def test_los_derechos_supuestos_marcan_incierto_aun_con_banderas_declaradas():
    cat = config("comisiones")
    cat["mercado"]["derechos"]["cedear"] = {"pct": "0.05", "fuente": "x", "supuesto": True}
    cat["mercado"]["iva_sobre_derechos"] = {"valor": True, "fuente": "x", "supuesto": True}
    propias = [
        {"broker": "iol", "plan": "estandar", "clase": "cedear", "campo": k, "valor": v, "desde": "2026-12-01"}
        for k, v in (("comision_pct", "0.5"), ("incluye_derechos", False), ("incluye_iva", False))
    ]
    d = costo_operacion(Decimal(100000), "iol", "estandar", "cedear", "compra", cat, comisiones_propias=propias)
    assert d.total_ars == Decimal("665.50") and d.incierto is True
    cat["mercado"]["derechos"]["cedear"].pop("supuesto")
    cat["mercado"]["iva_sobre_derechos"].pop("supuesto")
    d2 = costo_operacion(Decimal(100000), "iol", "estandar", "cedear", "compra", cat, comisiones_propias=propias)
    assert d2.total_ars == Decimal("665.50") and d2.incierto is False


def test_los_bonos_cer_usan_la_comision_de_letras_nota_n8():
    """N8: `_MAPA_CLASE_COSTO` manda `pesos` a `letras`: un bono CER se costea como letra (0,20 % y no 0,5 % en IOL)."""
    from inversor.dominio.costos.aplicacion_costos import _MAPA_CLASE_COSTO

    assert _MAPA_CLASE_COSTO["pesos"] == "letras" and _MAPA_CLASE_COSTO["bonos_usd"] == "bonos"


# --- contexto de decisión ---------------------------------------------------------------------------------------------


def _sembrar_corrida(repo) -> int:
    datos = {
        "version": "5.0.0",
        "fecha": "2026-12-19",
        "estado": "completa",
        "ccl": 1450.0,
        "renta_variable": [{"ticker": "SPY", "cedear": 20340.0}],
        "bonos": [],
        "pesos": {"letras": []},
    }
    return int(repo.guardar_corrida(datos, []))


def test_el_contexto_entrega_tarifario_estado_y_catalogo_con_derechos(repo):
    cid = _sembrar_corrida(repo)
    ctx0 = construir_contexto_decision(repo, corrida_id=cid)
    assert ctx0["comisiones"]["tarifario"] == [] and ctx0["comisiones"]["tarifario_estado"] == {}
    with time_machine.travel("2026-12-19 12:00:00-03:00", tick=False):
        _sembrar(repo)
        ctx = construir_contexto_decision(repo, corrida_id=cid)
    com = ctx["comisiones"]
    assert {f["broker"] for f in com["tarifario"]} == {"iol", "ppi", "bull"}
    assert set(com["tarifario"][0]) == {"broker", "plan", "clase", "campo", "valor", "fecha"}
    assert com["tarifario_estado"]["iol"]["procedencia"] == "tarifario de InvertirOnline, hoy"
    assert com["catalogo"]["mercado"]["derechos"]["cedear"]["supuesto"] is True
    assert ctx["huella"] != ctx0["huella"]
    # N7: el catálogo llega al cliente en el orden del archivo (de ahí depende el desempate)
    assert list(com["catalogo"]["brokers"]) == ["balanz", "cocos", "iol", "bull", "ppi", "ieb"]
    assert json.loads(json.dumps(com))["catalogo"]["brokers"].keys() == com["catalogo"]["brokers"].keys()


def test_el_orden_del_catalogo_decide_el_empate_de_punta_a_punta():
    """N7: dos brokers con tarifas idénticas empatan y gana el primero del catálogo, no el primero que se tildó."""
    cat = config("comisiones")
    filas = [
        {"broker": b, "plan": "estandar", "clase": c, "campo": k, "valor": v, "fecha": "2026-12-19"}
        for b in ("iol", "bull")
        for c in ("cedear", "letras", "bonos")
        for k, v in (("comision_pct", "0.5"), ("incluye_derechos", False), ("incluye_iva", False))
    ]
    cat["mercado"]["derechos"] = {c: {"pct": "0.05"} for c in ("cedear", "letras", "bonos", "acciones_ar")}
    cat["mercado"]["iva_sobre_derechos"] = {"valor": True}
    for orden in (["iol", "bull"], ["bull", "iol"]):
        r = comparar_brokers(
            ITEMS,
            CLASE,
            1_000_000,
            normalizar_seleccion(orden, list(cat["brokers"])),
            principal=None,
            planes={},
            catalogo=cat,
            comisiones_propias=(),
            tarifario=filas,
        )
        assert r["broker_elegido"] == "iol" and r["empatados"] == ["iol", "bull"]
    assert list(cat["brokers"]).index("iol") < list(cat["brokers"]).index("bull")


def test_compras_multibroker_con_las_tarifas_bajadas(repo):
    _sembrar(repo)
    filas, _, cat = app.tarifario_para_contexto(repo, hoy=date(2026, 12, 19))
    filas_plan = [
        {"ticker": "SPY", "clase": "mercado_amplio", "peso": 60.0},
        {"ticker": "LIQUIDEZ", "clase": "liquidez", "peso": 40.0},
    ]
    res = compras_multibroker(
        "aislado",
        filas_plan,
        "1000000",
        {"SPY": 20340.0},
        brokers=["iol", "ppi", "bull"],
        principal="ppi",
        planes={},
        plan_defecto="estandar",
        catalogo_costos=cat,
        comisiones_propias=(),
        tarifario=filas,
        lotes={"SPY": 1},
    )
    assert res["broker_elegido"] in ("iol", "bull") and res["compras"]["costo_total"] is not None


def test_n1_un_incierto_que_no_gano_y_podria_costar_menos_queda_marcado(repo):
    """N1: con los derechos supuestos de IOL, Bull (flags sin declarar) es incierto; si su costo optimista
    (solo comisión) es menor que el total del elegido, se lo lista para avisar «podría costar menos»."""
    _sembrar(repo)
    res = _comparar(repo, ["iol", "ppi", "bull"])
    assert res["broker_elegido"] == "iol"
    por = {c["broker"]: c for c in res["costos_por_broker"]}
    con_dato = [c for c in res["costos_por_broker"] if c["total_ars"] is not None]
    avisados = {x["broker"]: x for x in inciertos_que_podrian_ganar(con_dato, res["broker_elegido"])}
    # el elegido nunca se lista a sí mismo
    assert "iol" not in avisados
    for b, x in avisados.items():
        assert por[b]["incierto"] and Decimal(x["solo_comisiones_ars"]) < Decimal(por["iol"]["total_ars"])
        assert x["solo_comisiones_ars"] == por[b]["solo_comisiones_ars"]
    # Bull cobra 0,5 / 0,25 % sin IVA ni derechos declarados: solo comisiones contra el total de IOL
    assert "bull" in avisados
    # sin elegido no hay nada que avisar
    cat = config("comisiones")
    vacio = comparar_brokers(
        ITEMS,
        CLASE,
        1_000_000,
        normalizar_seleccion(["ieb"], list(cat["brokers"])),
        principal=None,
        planes={},
        catalogo=cat,
    )
    assert inciertos_que_podrian_ganar([], vacio["broker_elegido"]) == []


def test_n8_un_bono_cer_nunca_llega_a_la_clase_pesos_de_la_lista_de_compras():
    """N8: `_MAPA_CLASE_COSTO` manda `pesos` a `letras` (comisión y derechos de letras). Eso es correcto mientras en la
    clase `pesos` solo haya letras y liquidez; si un bono CER cayera ahí se costearía como letra y se subestimaría.
    Esta prueba falla si pasa."""
    from inversor.aplicacion.contexto_decision import _armar_planes_contexto
    from inversor.dominio.cartera.asignacion import LIQUIDEZ
    from inversor.dominio.cartera.decision_plazo import filas_desde_plan

    from tests.datos_sinteticos import paquete_g23 as g

    cer = {
        "ticker": "CER01",
        "tir": 0.07,
        "duracion": 1.5,
        "ley": "ar",
        "volumen": 5000,
        "spread": 0.02,
        "precio_ars": 100000.0,
        "indexacion": "cer",
        "moneda_pago": "ARS",
    }
    letras = {x["ticker"] for x in g.LETRAS}
    planes = _armar_planes_contexto(g.construir_paquete(), g.PERFIL, [*g.BONOS, cer], g.LETRAS, None)
    vistos = 0
    for clave, plan in planes.items():
        filas, _, _ = filas_desde_plan(plan, g.PERFIL)
        for f in filas:
            if f["clase"] == "pesos":
                vistos += 1
                assert f["ticker"] == LIQUIDEZ or f["ticker"] in letras, (clave, f["ticker"])
            assert not (f["ticker"] == "CER01" and f["clase"] == "pesos"), clave
    assert vistos > 0
