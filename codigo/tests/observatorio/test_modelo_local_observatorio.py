"""Modelo local, contexto y rendimiento del Observatorio (`15/03` §8 y §11, E30)."""

from __future__ import annotations

from inversor.aplicacion import observatorio_ia
from inversor.aplicacion.modelos_ia import RespuestaLLM, TipoTarea, Uso
from inversor.aplicacion.observatorio_ia import AVISO_CONTEXTO_OLLAMA

_DISPONIBLES = {"ar.riesgo.valor": ("500", "riesgo país")}
_SERIES = {"ar.riesgo", "ar.ccl", "mundo.t10"}

_TESIS_COMPACTA = {
    "panorama": {"nacional": "Estable.", "internacional": "Sin cambios."},
    "ejes": [
        {
            "eje": "AR-MON",
            "estado": "mejora",
            "conviccion": "media",
            "lectura": "Compra de reservas según [[AR-MON.1]].",
            "a_favor": ["Mejora según [[AR-MON.1]]."],
            "en_contra": [],
            "cambiaria_mi_vision": "Un dato distinto.",
        }
    ],
    "escenarios": [
        {
            "nombre": "base",
            "verosimilitud": "mas_probable",
            "narrativa": "Continúa.",
            "disparadores": [],
            "implicancias": [{"clase": "bonos_usd", "efecto": "favorece", "por_que": "acumulación de reservas"}],
        },
        {
            "nombre": "favorable",
            "verosimilitud": "posible",
            "narrativa": "Acelera.",
            "disparadores": [],
            "implicancias": [{"clase": "bonos_usd", "efecto": "favorece", "por_que": "mayor acumulación"}],
        },
        {
            "nombre": "adverso",
            "verosimilitud": "poco_probable",
            "narrativa": "Se revierte.",
            "disparadores": [],
            "implicancias": [{"clase": "bonos_usd", "efecto": "perjudica", "por_que": "pérdida de reservas"}],
        },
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
    "incertidumbres": [],
    "autocritica": "",
}


def _hecho_compacto():
    return {
        "codigo": "AR-MON.1",
        "eje": "AR-MON",
        "afirmacion": "El BCRA compró reservas.",
        "tipo": "dato_oficial",
        "actores": ["BCRA"],
        "efecto": {"direccion": "positivo", "sobre": "reservas"},
        "confianza": "alta",
        "fuentes_distintas": 1,
        "citas": [{"doc": "D1", "fuente": "BCRA", "oficial": True, "fecha": "2026-12-09", "texto": "..."}],
    }


class _PasarelaLocalCompacta:
    """Simula un modelo local de 16.000 tokens de contexto que entrega la tesis sin cortes."""

    def generar(self, pedido):
        if pedido.tarea == TipoTarea.CRITICO_TESIS:
            datos = {"veredicto": "aprobar", "observaciones": []}
        else:
            datos = _TESIS_COMPACTA
        return RespuestaLLM(
            datos=datos,
            texto=None,
            uso=Uso(entrada=200, salida=400),
            fuentes={},
            proveedor="local",
            modelo="qwen3:14b",
            nivel="local",
            latencia_ms=4000,
            costo_usd="0.00",
        )


class _PasarelaLocalCortada:
    """Simula un modelo local que corta la salida por contexto corto y nunca entrega JSON válido."""

    def generar(self, pedido):
        return RespuestaLLM(
            datos=None,
            texto='{"panorama": {"nacional": "...',  # JSON truncado: finish_reason="length"
            uso=Uso(entrada=16000, salida=200),
            fuentes={},
            proveedor="local",
            modelo="qwen3:14b",
            nivel="local",
            latencia_ms=9000,
            costo_usd="0.00",
        )


def test_pensador_local_16k_completa_en_perfil_compacto_sin_errores_de_contexto():
    """Con el presupuesto de `pensador` en perfil compacto (9.000 tok, `15/03` §8), el análisis completa."""
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho_compacto()],
        foto_compacta="foto compacta",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=_PasarelaLocalCompacta(),
        max_tokens_entrada=9000,
    )
    assert salida["estado"] in ("lista", "parcial")
    assert salida["proveedor"] == "local"
    assert not any(AVISO_CONTEXTO_OLLAMA in a for a in salida["avisos"])


def test_pensador_local_corte_de_contexto_agrega_el_aviso_fijo_de_ollama():
    """Si el local corta por contexto corto, la tesis queda `fallida` y se agrega el aviso fijo de `03` §8."""
    salida = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=[_hecho_compacto()],
        foto_compacta="foto compacta",
        tesis_anterior=None,
        series_disponibles=_SERIES,
        disponibles=_DISPONIBLES,
        pasarela=_PasarelaLocalCortada(),
        max_tokens_entrada=9000,
    )
    assert salida["estado"] == "fallida"
    assert any(AVISO_CONTEXTO_OLLAMA in a for a in salida["avisos"])
