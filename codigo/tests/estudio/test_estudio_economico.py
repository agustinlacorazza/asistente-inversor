"""G19: el estudio completo (ocho módulos, síntesis del jefe, comité y controles) con un cliente simulado."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal

from inversor.aplicacion.estudio_economico import hacer_estudio
from inversor.aplicacion.modelos_ia import PedidoLLM, RespuestaLLM, Uso
from inversor.dominio.estudio.cuaderno import armar_cuaderno
from inversor.dominio.estudio.modulos import MODULOS
from inversor.nucleo.tipos_ia import Nivel, TipoTarea

HOY = date(2026, 12, 18)


def _cuaderno():
    def d(v0, paso, n=400):
        return [(HOY - timedelta(days=n - 1 - i), v0 + paso * i) for i in range(n)]

    return armar_cuaderno(
        {
            "bcra:badlar": d(60.0, -0.05),
            "bcra:rem_12m": [(HOY, 24.0)],
            "bcra:inflacion_mensual": [(HOY - timedelta(days=30 * i), 2.0) for i in range(12, -1, -1)],
            "dolar:ccl": d(1000.0, 0.5),
            "dolar:oficial": d(950.0, 0.45),
            "riesgo_pais": d(900.0, -0.2),
        },
        HOY,
    )


def _mec(canal="tasas"):
    return {
        "causa": "La tasa real positiva encarece el crédito para empresas y familias.",
        "efecto": "Se enfría la demanda y cede la presión sobre los precios en el mediano plazo.",
        "canal": canal,
        "evidencia": ["{{est.deriv.tasa_real_ex_ante}}", "{{est.ar.badlar.valor}}"],
    }


def _modulo(id_, nombre, tendencia="mejora"):
    return {
        "modulo": id_,
        "titulo": nombre,
        "tendencia": tendencia,
        "conviccion": "media",
        "diagnostico": "La BADLAR está en {{est.ar.badlar.valor}} y la inflación esperada en {{est.ar.rem.valor}}; "
        "el CCL cotiza a {{est.ar.ccl.valor}} y el riesgo país en {{est.ar.riesgo.valor}}. " * 2,
        "mecanismos": [_mec(), _mec("expectativas")],
        "riesgos": ["Un salto cambiario licuaría el rendimiento real."],
        "que_cambiaria_el_cuadro": ["Una aceleración de la inflación mensual."],
        "brechas_de_datos": [],
    }


SINTESIS = {
    "tesis_central": (
        "La baja de tasas con inflación a la baja sostiene una desinflación gradual con actividad frágil. "
    )
    * 3,
    "interacciones": [_mec(), _mec("tipo_de_cambio")],
    "escenarios": [
        {
            "nombre": n,
            "verosimilitud": v,
            "narrativa": "Un escenario con su lógica y su disparador explícito. " * 2,
            "disparadores": ["Brecha"],
        }
        for n, v in (("adverso", "poco_probable"), ("favorable", "posible"), ("base", "mas_probable"))
    ],
    "por_clase": [
        {"clase": c, "h3": "neutral", "h6": "favorece", "h12": "incierto", "motivo": "Depende de la tasa real."}
        for c in ("pesos", "bonos_usd", "mercado_amplio", "tecnologia_ia", "energia", "refugio")
    ],
    "que_vigilar": ["Reservas"],
    "limites": ["Faltan datos fiscales."],
}


class Simulada:
    def __init__(self, falla_modulo=None, observa=False, tarea_falla=None):
        self.llamadas: list[PedidoLLM] = []
        self.falla_modulo = falla_modulo
        self.observa = observa
        self.tarea_falla = tarea_falla

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        self.llamadas.append(pedido)
        texto = pedido.mensajes[-1].texto
        if pedido.tarea == self.tarea_falla:
            datos = {"basura": 1}
        elif pedido.tarea == TipoTarea.ECONOMISTA_MODULO:
            id_ = next(m.id for m in MODULOS if f"MÓDULO {m.id}" in texto)
            datos = (
                {"basura": 1}
                if id_ == self.falla_modulo
                else _modulo(id_, next(m.nombre for m in MODULOS if m.id == id_))
            )
        elif pedido.tarea == TipoTarea.ECONOMISTA_JEFE:
            datos = SINTESIS
        elif pedido.tarea == TipoTarea.COMITE_ESTUDIO:
            obj = [{"modulo": "M2", "tipo": "evidencia", "detalle": "Falta contrastar con el REM."}]
            datos = {"veredicto": "observar" if self.observa else "aprobar", "objeciones": obj if self.observa else []}
        else:  # reparar_salida: no sabe reparar
            datos = {"basura": 1}
        return RespuestaLLM(
            datos=datos,
            texto=json.dumps(datos),
            uso=Uso(entrada=100, salida=50),
            fuentes={},
            proveedor="local",
            modelo="qwen3:14b",
            nivel=Nivel.LOCAL,
            latencia_ms=5,
            costo_usd=Decimal("0"),
        )


def test_estudio_completo_hace_ocho_modulos_sintesis_y_comite():
    p = Simulada()
    e = hacer_estudio(_cuaderno(), p, hoy=HOY)
    assert e["estado"] == "ok"
    assert [m["id"] for m in e["modulos"]] == [f"M{i}" for i in range(1, 9)]
    assert all(m["estado"] == "ok" for m in e["modulos"])
    tareas = [c.tarea for c in p.llamadas]
    assert tareas.count(TipoTarea.ECONOMISTA_MODULO) == 8
    assert tareas.count(TipoTarea.ECONOMISTA_JEFE) == 1 and tareas.count(TipoTarea.COMITE_ESTUDIO) == 1
    assert [x["nombre"] for x in e["sintesis"]["escenarios"]] == ["base", "favorable", "adverso"]  # orden fijo


def test_las_marcas_se_reemplazan_por_cifras_con_fuente():
    e = hacer_estudio(_cuaderno(), Simulada(), hoy=HOY)
    texto = json.dumps(e, ensure_ascii=False)
    assert "{{est." not in texto
    assert "% TNA" in e["modulos"][2]["contenido"]["diagnostico"]
    assert e["marcas"]["est.ar.badlar.valor"]["fuente"] == "BCRA"


def test_un_modulo_que_falla_no_tira_el_estudio():
    e = hacer_estudio(_cuaderno(), Simulada(falla_modulo="M5"), hoy=HOY)
    assert e["estado"] == "parcial"
    m5 = next(m for m in e["modulos"] if m["id"] == "M5")
    assert m5["estado"] == "fallido" and m5["contenido"] is None
    assert e["sintesis"] is not None and any("M5" in a for a in e["avisos"])


def test_si_falla_el_jefe_quedan_los_modulos():
    e = hacer_estudio(_cuaderno(), Simulada(tarea_falla=TipoTarea.ECONOMISTA_JEFE), hoy=HOY)
    assert e["estado"] == "parcial" and e["sintesis"] is None
    assert sum(m["estado"] == "ok" for m in e["modulos"]) == 8
    assert "{{est." not in json.dumps(e, ensure_ascii=False)


def test_si_el_comite_observa_el_jefe_corrige_una_vez():
    p = Simulada(observa=True)
    e = hacer_estudio(_cuaderno(), p, hoy=HOY)
    assert [c.tarea for c in p.llamadas].count(TipoTarea.ECONOMISTA_JEFE) == 2
    assert e["revision"]["veredicto"] == "observar" and e["revision"]["objeciones"]


def test_sin_datos_suficientes_no_llama_a_la_ia():
    p = Simulada()
    e = hacer_estudio(armar_cuaderno({}, HOY), p, hoy=HOY)
    assert e["estado"] == "no_disponible" and p.llamadas == []


def test_a_la_ia_solo_van_datos_de_mercado():
    p = Simulada()
    hacer_estudio(_cuaderno(), p, hoy=HOY)
    todo = " ".join(m.texto for c in p.llamadas for m in c.mensajes).lower()
    for prohibido in ("aporte_mensual", "tenencia", "patrimonio", "comitente"):
        assert prohibido not in todo
    assert all(not c.buscar for c in p.llamadas)


def test_la_cancelacion_corta_el_estudio():
    p = Simulada()
    e = hacer_estudio(_cuaderno(), p, hoy=HOY, cancelado=lambda: len(p.llamadas) >= 2)
    assert e["estado"] == "cancelado" and len(p.llamadas) == 2


def test_las_metricas_de_calidad_se_calculan():
    e = hacer_estudio(_cuaderno(), Simulada(), hoy=HOY)
    m = e["metricas"]
    assert m["modulos_ok"] == 8 and m["marcas_citadas"] >= 8 and m["marcas_por_modulo"] > 0
