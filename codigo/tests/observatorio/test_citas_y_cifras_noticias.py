"""Pruebas de verificación textual de citas, cifras citadas y `completar()` con `[[...]]` (E26, `15/03` §4-§5, T41)."""

from __future__ import annotations

from inversor.aplicacion.ia import completar, completar_con_notas
from inversor.dominio.observatorio.citas import extraer_cifras_afirmacion, verificar_hechos_eje


def _docs_eje() -> tuple[list[dict], dict[str, dict]]:
    meta = [
        {
            "doc": "D101",
            "fuente": "bcra_comunicaciones_a",
            "oficial": True,
            "fecha": "2026-12-08",
            "titulo": "ejemplo inventado BCRA ajusto tasa de referencia al 35% nominal anual",
            "url": "https://www.bcra.gob.ar/c101",
        },
        {
            "doc": "D102",
            "fuente": "ambito",
            "oficial": False,
            "fecha": "2026-12-08",
            "titulo": "ejemplo inventado tension en reservas por pagos de 1200 millones",
            "url": "https://www.ambito.com/n102",
        },
    ]
    completos = {
        "D101": {
            "titulo": meta[0]["titulo"],
            "resumen": "El Directorio fijo la tasa en 35% y los encajes en 250 puntos basicos.",
            "texto": "Comunicado oficial del BCRA con valor US$ 1500 millones de liquidez.",
        },
        "D102": {
            "titulo": meta[1]["titulo"],
            "resumen": "Operadores estiman vencimientos cercanos a 1200 millones esta semana.",
            "texto": None,
        },
    }
    return meta, completos


def test_verificar_hechos_acepta_cita_exacta_y_cifra_literal_t41():
    docs_eje, docs_comp = _docs_eje()
    entrega = {
        "eje": "AR-MON",
        "hechos": [
            {
                "afirmacion": "ejemplo inventado el BCRA fijo la tasa en 35% y liquidez de US$ 1500 millones.",
                "tipo": "dato_oficial",
                "actores": ["BCRA"],
                "efecto": {"direccion": "neutral", "sobre": "AR-MON"},
                "citas": [
                    {"doc": "D101", "texto": "fijo la tasa en 35%"},
                    {"doc": "D101", "texto": "US$ 1500 millones de liquidez"},
                ],
                "confianza": "alta",
            },
            {
                "afirmacion": "El Tesoro enfrentara pagos por 1200 millones segun medio privado.",
                "tipo": "dato_oficial",  # debe bajar a analisis_de_terceros y confianza baja (medio único)
                "actores": ["Tesoro"],
                "efecto": {"direccion": "negativo", "sobre": "AR-DEU"},
                "citas": [{"doc": "D102", "texto": "vencimientos cercanos a 1200 millones"}],
                "confianza": "alta",
            },
        ],
        "sin_novedades": False,
    }
    validos, descartados = verificar_hechos_eje(
        entrega, eje="AR-MON", docs_del_eje=docs_eje, documentos_por_tag=docs_comp
    )
    assert not descartados
    assert len(validos) == 2
    assert validos[0]["codigo"] == "AR-MON.1"
    assert validos[0]["tipo"] == "dato_oficial"
    assert validos[0]["confianza"] == "alta"

    assert validos[1]["codigo"] == "AR-MON.2"
    assert validos[1]["tipo"] == "analisis_de_terceros"
    assert validos[1]["confianza"] == "baja"


def test_verificar_hechos_descarta_cifra_sin_cita_cita_inexistente_y_doc_fuera_eje():
    docs_eje, docs_comp = _docs_eje()
    entrega = {
        "eje": "AR-MON",
        "hechos": [
            {
                "afirmacion": "El BCRA subio la tasa al 42% esta tarde.",  # 42% no esta en la cita
                "tipo": "dato_oficial",
                "actores": ["BCRA"],
                "efecto": {"direccion": "negativo", "sobre": "AR-MON"},
                "citas": [{"doc": "D101", "texto": "fijo la tasa en 35%"}],
                "confianza": "alta",
            },
            {
                "afirmacion": "El Directorio mantuvo sin cambios los encajes.",  # cita alterada (no textual)
                "tipo": "decision",
                "actores": ["BCRA"],
                "efecto": {"direccion": "neutral", "sobre": "AR-MON"},
                "citas": [{"doc": "D101", "texto": "mantuvo sin cambios exactos los encajes"}],
                "confianza": "media",
            },
            {
                "afirmacion": "Nota inventada sobre otro documento fuera del eje.",
                "tipo": "anuncio",
                "actores": ["FMI"],
                "efecto": {"direccion": "mixto", "sobre": "AR-DEU"},
                "citas": [{"doc": "D999", "texto": "documento fuera del eje actual"}],
                "confianza": "media",
            },
            {
                "afirmacion": "El BCRA fijo encajes en 25 puntos segun estimacion.",  # '25' no debe matchear '250'
                "tipo": "dato_oficial",
                "actores": ["BCRA"],
                "efecto": {"direccion": "neutral", "sobre": "AR-MON"},
                "citas": [{"doc": "D101", "texto": "encajes en 250 puntos"}],
                "confianza": "alta",
            },
        ],
        "sin_novedades": False,
    }
    assert "250" in extraer_cifras_afirmacion("encajes en 250 puntos")
    validos, descartados = verificar_hechos_eje(
        entrega, eje="AR-MON", docs_del_eje=docs_eje, documentos_por_tag=docs_comp
    )
    assert validos == []
    motivos = [d["motivo"] for d in descartados]
    assert "cifra_sin_cita" in motivos
    assert "cita_inexistente" in motivos
    assert "doc_fuera_del_eje" in motivos


def test_completar_resuelve_referencias_y_elimina_frases_con_hecho_o_cifra_invalida():
    disponibles = {"ar.riesgo.valor": ("720", "Riesgo país")}
    hechos = {
        "AR-MON.1": {
            "codigo": "AR-MON.1",
            "afirmacion": "El BCRA fijo tasa de 35%.",
            "citas": [{"fuente": "bcra", "fecha": "2026-12-08", "url": "https://bcra.gob.ar/1", "texto": "tasa 35%"}],
        }
    }
    texto = (
        "El riesgo cerró en {{ar.riesgo.valor}} tras el anuncio [[AR-MON.1]]. "
        "Esta frase cita un hecho falso [[AR-DEU.99]]. "
        "Esta inventa un 48% aunque cite bien."
    )
    limpio, malas = completar(texto, disponibles, hechos_validos=hechos)
    assert "720" in limpio
    assert "AR-DEU.99" not in limpio
    assert "48%" not in limpio
    assert len(malas) == 2

    limpio_n, malas_n, notas = completar_con_notas(texto, disponibles, hechos_validos=hechos)
    assert "[1]" in limpio_n
    assert len(notas) == 1
    assert notas[0]["codigo"] == "AR-MON.1"
    assert len(malas_n) == 2
