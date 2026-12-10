"""Pruebas de contratos Pydantic, esquema `entregar_hechos` y ruta `lector_noticias` (E26)."""

from __future__ import annotations

import pytest
from inversor.aplicacion import ia as app_ia
from inversor.config.carga import ia_config
from inversor.dominio.observatorio.modelos import (
    Cita,
    HechosEje,
    esquema_strict_de_modelo,
)
from inversor.nucleo.tipos_ia import TipoTarea
from pydantic import ValidationError


def test_config_ia_incluye_ruta_lector_noticias_y_tipo_tarea():
    cfg = ia_config()
    assert TipoTarea.LECTOR_NOTICIAS in cfg.rutas
    ruta = cfg.rutas[TipoTarea.LECTOR_NOTICIAS]
    assert "salida_estructurada" in ruta.requiere
    assert any(d.proveedor == "local" for d in ruta.destinos)
    assert "entregar_hechos" in app_ia.HERRAMIENTAS
    assert app_ia._TAREA_POR_ROL["lector_noticias"] == TipoTarea.LECTOR_NOTICIAS
    assert app_ia.PLAZOS_TAREA_S["lector_noticias"] == 90.0
    assert app_ia.MAX_TOKENS_SALIDA_TAREA["lector_noticias"] == 1500


def test_modelos_observatorio_validan_y_generan_esquema_sin_ref():
    esquema = esquema_strict_de_modelo(HechosEje)
    assert esquema["additionalProperties"] is False
    assert set(esquema["required"]) == {"eje", "hechos", "sin_novedades"}
    assert "$defs" not in str(esquema)

    muestra = {
        "eje": "AR-DEU",
        "hechos": [
            {
                "afirmacion": "ejemplo inventado el Tesoro adjudico 105% de los vencimientos.",
                "tipo": "dato_oficial",
                "actores": ["Tesoro"],
                "efecto": {"direccion": "positivo", "sobre": "AR-DEU"},
                "citas": [{"doc": "D1234", "texto": "adjudico 105% de"}],
                "confianza": "alta",
            }
        ],
        "sin_novedades": False,
    }
    parsed = HechosEje.model_validate(muestra)
    assert parsed.eje == "AR-DEU"
    assert app_ia._validar(muestra, esquema) == muestra

    # Acepta tanto ID numérico como hash corto canónico
    assert Cita(doc="Da1b2c3d4e5", texto="texto literal valido").doc == "Da1b2c3d4e5"

    with pytest.raises(ValidationError):
        Cita(doc="MAL_ID", texto="texto largo suficiente")
    with pytest.raises(ValidationError):
        Cita(doc="D1", texto="corto")
