"""Pruebas del pensador, el crítico y sus controles (`15/03` §7-§10, E27; marcas de seguimiento, E28)."""

from __future__ import annotations

from inversor.aplicacion import observatorio_ia
from inversor.aplicacion.analisis_ia import _marcas_seguimiento
from inversor.aplicacion.modelos_ia import RespuestaLLM, TipoTarea, Uso


def test_marcas_seguimiento_formatea_resultado_y_sigmas():
    evaluaciones = [
        {"codigo": "S1", "serie": "riesgo_pais", "resultado": "cumplida", "cambio_en_sigmas": "2.345"},
        {"codigo": "S2", "serie": "dolar:ccl", "resultado": "sin_datos", "cambio_en_sigmas": None},
    ]
    marcas = _marcas_seguimiento(evaluaciones)
    assert marcas["seg.S1.cambio"][0] == "cumplida (+2.3σ)"
    assert "riesgo_pais" in marcas["seg.S1.cambio"][1]
    assert marcas["seg.S2.cambio"][0] == "sin_datos"


def test_marcas_seguimiento_sin_evaluaciones_da_vacio():
    assert _marcas_seguimiento(()) == {}
    assert _marcas_seguimiento(None) == {}


def _hecho(codigo="AR-MON.1", fuente="bcra_comunicaciones_a"):
    return {
        "codigo": codigo,
        "eje": "AR-MON",
        "afirmacion": "ejemplo inventado: el BCRA subió la tasa al 35%.",
        "tipo": "dato_oficial",
        "actores": ["BCRA"],
        "efecto": {"direccion": "positivo", "sobre": "AR-MON"},
        "confianza": "alta",
        "fuentes_distintas": 1,
        "citas": [
            {
                "doc": "D1",
                "fuente": fuente,
                "oficial": True,
                "fecha": "2026-12-05",
                "titulo": "ejemplo inventado",
                "url": "https://oficial.test/1",
                "texto": "subió la tasa al 35%",
            }
        ],
    }


def _escenario(nombre, verosimilitud):
    return {
        "nombre": nombre,
        "verosimilitud": verosimilitud,
        "narrativa": "narrativa sin cifras ni marcas.",
        "disparadores": ["un disparador"],
        "implicancias": [{"clase": "bonos_usd", "efecto": "favorece", "por_que": "por una razón cualquiera"}],
    }


def _tesis_valida():
    return {
        "panorama": {"nacional": "Panorama nacional citando [[AR-MON.1]].", "internacional": "Panorama externo."},
        "ejes": [
            {
                "eje": "AR-MON",
                "estado": "mejora",
                "conviccion": "alta",
                "lectura": "Lectura del eje.",
                "a_favor": ["Mejora según [[AR-MON.1]]."],
                "en_contra": ["Podría revertirse {{ar.riesgo.valor}}."],
                "cambiaria_mi_vision": "Un dato distinto.",
            },
            {
                "eje": "AR-INF",
                "estado": "estable",
                "conviccion": "media",
                "lectura": "Lectura.",
                "a_favor": ["Dato sin evidencia."],
                "en_contra": [],
                "cambiaria_mi_vision": "x",
            },
            {
                "eje": "AR-DEU",
                "estado": "incierto",
                "conviccion": "baja",
                "lectura": "Lectura.",
                "a_favor": [],
                "en_contra": [],
                "cambiaria_mi_vision": "x",
            },
        ],
        "escenarios": [
            _escenario("base", "mas_probable"),
            _escenario("favorable", "posible"),
            _escenario("adverso", "poco_probable"),
        ],
        "senales": [
            {
                "serie": "ar.riesgo",
                "condicion": "baja",
                "magnitud": "moderada",
                "plazo_dias": 60,
                "escenario": "base",
                "descripcion": "Si el riesgo país baja.",
            },
            {
                "serie": "ar.ccl",
                "condicion": "sube",
                "magnitud": "leve",
                "plazo_dias": 30,
                "escenario": "adverso",
                "descripcion": "Si el CCL sube.",
            },
            {
                "serie": "mundo.t10",
                "condicion": "sube",
                "magnitud": "fuerte",
                "plazo_dias": 90,
                "escenario": "favorable",
                "descripcion": "Si la tasa a 10 años sube.",
            },
        ],
        "cambios_vs_anterior": [],
        "incertidumbres": ["No se sabe esto."],
        "autocritica": "Sin tesis anterior para comparar.",
    }


class _PasarelaFija:
    """Devuelve la misma entrega para `entregar_tesis` y aprueba siempre en `revisar_tesis`."""

    def __init__(self, entregas_pensador, entrega_critico=None):
        self.entregas_pensador = list(entregas_pensador)
        self.entrega_critico = entrega_critico or {"veredicto": "aprobar", "observaciones": []}
        self.pedidos = []

    def generar(self, pedido):
        self.pedidos.append(pedido)
        if pedido.tarea == TipoTarea.CRITICO_TESIS:
            datos = self.entrega_critico
        elif pedido.tarea in (TipoTarea.PENSADOR, TipoTarea.REPARAR_SALIDA):
            datos = self.entregas_pensador.pop(0) if self.entregas_pensador else None
        else:
            raise AssertionError(f"tarea inesperada: {pedido.tarea}")
        return RespuestaLLM(
            datos=datos,
            texto=None,
            uso=Uso(entrada=100, salida=50),
            fuentes={},
            proveedor="claude",
            modelo="m1",
            nivel="paid_tier",
            latencia_ms=10,
            costo_usd="0.01",
        )


_DISPONIBLES = {"ar.riesgo.valor": ("500", "riesgo país")}
_SERIES = {"ar.riesgo", "ar.ccl", "mundo.t10"}


def test_tesis_valida_queda_lista_con_notas_y_sin_quitar_de_mas():
    pas = _PasarelaFija([_tesis_valida()])
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    assert salida["estado"] == "lista"
    assert "[1]" in salida["tesis"]["panorama"]["nacional"]
    assert len(salida["tesis"]["ejes"]) == 3
    # El eje AR-INF tenía un argumento sin marca ni referencia: se descarta.
    assert salida["tesis"]["ejes"][1]["a_favor"] == []
    assert salida["quitadas"] >= 1


def test_json_invalido_repara_una_vez_y_despues_sigue(request=None):
    pas = _PasarelaFija([{"invalido": True}, _tesis_valida()])
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    assert salida["estado"] == "lista"


def test_dos_escenarios_se_rechaza_tras_un_intento_de_reparar():
    invalida = {
        **_tesis_valida(),
        "escenarios": [_escenario("base", "mas_probable"), _escenario("favorable", "posible")],
    }
    pas = _PasarelaFija([invalida, invalida])
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    assert salida["estado"] == "fallida"
    assert salida["tesis"] is None


def test_base_que_no_es_mas_probable_se_repara_con_una_version_correcta():
    invalida = {
        **_tesis_valida(),
        "escenarios": [
            _escenario("base", "posible"),
            _escenario("favorable", "mas_probable"),
            _escenario("adverso", "poco_probable"),
        ],
    }
    pas = _PasarelaFija([invalida, _tesis_valida()])
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    assert salida["estado"] == "lista"


def test_senal_de_serie_inexistente_se_descarta_y_puede_dejar_parcial():
    senales_invalidas = [{**s, "serie": "ar.serie_inventada"} for s in _tesis_valida()["senales"]]
    tesis = {**_tesis_valida(), "senales": senales_invalidas}
    pas = _PasarelaFija([tesis])
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    assert salida["tesis"]["senales"] == []
    assert salida["estado"] == "parcial"


def test_implicancia_de_clase_repetida_se_descarta():
    # El esquema estricto ya impide una clase fuera de la lista fija; lo que puede pasar es que el
    # pensador repita la misma clase dos veces en un escenario.
    tesis = _tesis_valida()
    tesis["escenarios"][0]["implicancias"].append(
        {"clase": "bonos_usd", "efecto": "perjudica", "por_que": "otra razón"}
    )
    pas = _PasarelaFija([tesis])
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    base_esc = next(e for e in salida["tesis"]["escenarios"] if e["nombre"] == "base")
    assert len(base_esc["implicancias"]) == 1


def test_critico_observa_y_el_pensador_corrige_una_vez():
    tesis_corregida = _tesis_valida()
    tesis_corregida["ejes"][0]["lectura"] = "Lectura corregida tras la crítica."
    pas = _PasarelaFija(
        [_tesis_valida(), tesis_corregida],
        entrega_critico={
            "veredicto": "observar",
            "observaciones": [{"tipo": "evidencia_debil", "eje": "AR-MON", "detalle": "poca evidencia"}],
        },
    )
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    assert salida["tesis"]["ejes"][0]["lectura"] == "Lectura corregida tras la crítica."
    assert salida["revision"]["veredicto"] == "observar"
    tareas = [p.tarea for p in pas.pedidos]
    assert tareas.count(TipoTarea.PENSADOR) == 2
    assert tareas.count(TipoTarea.CRITICO_TESIS) == 1


def test_critico_aprueba_no_hay_correccion():
    pas = _PasarelaFija([_tesis_valida()])
    observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    tareas = [p.tarea for p in pas.pedidos]
    assert tareas.count(TipoTarea.PENSADOR) == 1


def test_critico_que_falla_no_rompe_el_pensamiento():
    class _PasarelaCriticoRoto(_PasarelaFija):
        def generar(self, pedido):
            if pedido.tarea == TipoTarea.CRITICO_TESIS:
                raise RuntimeError("proveedor caído")
            return super().generar(pedido)

    pas = _PasarelaCriticoRoto([_tesis_valida()])
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho()],
        foto_compacta="foto",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=pas,
    )
    assert salida["estado"] == "lista"
    assert salida["revision"] is None
    assert any("critico_tesis" in a for a in salida["avisos"])


def test_sin_tesis_anterior_lo_dice_la_tesis_no_el_codigo():
    assert observatorio_ia.compactar_tesis_anterior(None) is None


def test_tesis_anterior_se_compacta_sin_texto_largo():
    tesis_ant = {
        "contenido": {
            "panorama": {"nacional": "texto muy largo que no debería viajar"},
            "ejes": [{"eje": "AR-MON", "estado": "mejora", "conviccion": "alta", "lectura": "no debería estar"}],
            "escenarios": [{"nombre": "base", "verosimilitud": "mas_probable", "narrativa": "no debería estar"}],
            "senales": [{"serie": "ar.riesgo", "condicion": "baja"}],
        }
    }
    compacta = observatorio_ia.compactar_tesis_anterior(tesis_ant)
    assert compacta == {
        "ejes": [{"eje": "AR-MON", "estado": "mejora", "conviccion": "alta"}],
        "escenarios": [{"nombre": "base", "verosimilitud": "mas_probable"}],
        "senales": [{"serie": "ar.riesgo", "condicion": "baja"}],
    }
