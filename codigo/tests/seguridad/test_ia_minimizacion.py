"""Pruebas de minimización de datos hacia la IA (`06` §5 y `13` §6-§7)."""

from __future__ import annotations

from inversor.aplicacion import ia as agentes

NOMBRES_PROHIBIDOS = ("Balanz", "Cocos", "InvertirOnline", "Bull Market", "PPI", "IEB", "cocosc", "balanz")


def test_ia_nunca_recibe_nombres_de_brokers_ni_montos_de_comision_en_pesos():
    datos_sinteticos = {
        "fecha": "2026-12-08",
        "tablero": {"argentina": [], "mundo": []},
        "renta_variable": [],
        "acciones_ar": [],
        "bonos": [],
        "pesos": {"letras": []},
        "recomendacion": {"filas": [{"ticker": "SPY", "peso": 100.0}]},
        "perfil": {"aporte_mensual_ars": 500000},
        "costos_ia": {
            "plan_moderado_3m": {"ida_vuelta_pct": 0.9},
            "cedear": {"ahorro_mas_barato_pct": 0.4},
            "broker_principal": "Cocos Capital",
            "broker_mas_barato_cedear": "Balanz",
        },
    }

    disponibles = agentes.marcas(datos_sinteticos)
    bloque = agentes._bloque_datos(disponibles)

    # En la foto enviada al modelo NO deben figurar los nombres reales de brokers ni el aporte en pesos
    for prohibido in (*NOMBRES_PROHIBIDOS, "500000", "500.000", "ARS "):
        assert prohibido.lower() not in bloque.lower(), f"Se filtró '{prohibido}' hacia el prompt de la IA"

    # Las marcas de costos en porcentaje y marcas simbólicas de brokers sí están disponibles
    assert "costos.plan_moderado_3m.ida_vuelta_pct" in disponibles
    assert "broker.principal" in disponibles

    # Y al renderizar la salida final en español para la persona, la marca se reemplaza correctamente
    texto_ia, malas = agentes.completar(
        "En el plan moderado a 3 meses, los costos se llevan {{costos.plan_moderado_3m.ida_vuelta_pct}}; "
        "en {{broker.mas_barato.cedear}} ahorrás {{costos.cedear.ahorro_mas_barato_pct}}.",
        disponibles,
    )
    assert not malas
    assert "0,9%" in texto_ia
    assert "Balanz" in texto_ia
    assert "0,4 pp" in texto_ia
