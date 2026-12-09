"""Pruebas unitarias de clasificación determinista de documentos (`15/02` §2, `15/05` §5.2)."""

from __future__ import annotations

from datetime import datetime, timezone

from inversor.config.carga import config as cargar_config
from inversor.dominio.observatorio import clasificacion
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido


def _doc(titulo: str, resumen: str | None = None, texto: str | None = None) -> DocumentoNormalizado:
    return DocumentoNormalizado(
        fuente="bcra_prensa",
        origen="feed",
        url="https://ejemplo.test/nota",
        url_segura=True,
        huella_url="a" * 64,
        titulo=titulo,
        resumen=resumen,
        texto=texto,
        idioma="es",
        ambito="nacional",
        oficial=True,
        publicado=datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, resumen, texto),
    )


def _ejes_prueba() -> list[dict]:
    return [
        {
            "id": "AR-INF",
            "nombre": "Inflación y precios",
            "ambito": "nacional",
            "palabras": {"inflacion": 3, "ipc": 3, "precios minoristas": 3, "tasa": 2},
            "entidades": {"INDEC": ["INDEC", "instituto de estadistica"]},
            "excluir": ["natalidad", "egos"],
            "series": ["ar.inflacion"],
            "clases": ["pesos"],
        },
        {
            "id": "AR-MON",
            "nombre": "Política monetaria",
            "ambito": "nacional",
            "palabras": {"tasa de politica": 3, "bcra": 2, "liquidez": 2},
            "entidades": {"BCRA": ["BCRA", "Banco Central"]},
            "excluir": [],
            "series": ["ar.badlar"],
            "clases": ["pesos"],
        },
        {
            "id": "AR-CAM",
            "nombre": "Tipo de cambio",
            "ambito": "nacional",
            "palabras": {"dolar": 2, "brecha": 2},
            "entidades": {"BCRA": ["BCRA"]},
            "excluir": [],
            "series": ["ar.ccl"],
            "clases": ["pesos", "bonos_usd"],
        },
        {
            "id": "MU-FED",
            "nombre": "Reserva Federal",
            "ambito": "internacional",
            "palabras": {"fomc": 3, "reserva federal": 3},
            "entidades": {"Reserva Federal": ["Fed", "Reserva Federal"]},
            "excluir": [],
            "series": ["mundo.t10"],
            "clases": ["mercado_amplio"],
        },
    ]


def test_puntaje_titulo_por_3_excluir_por_oracion_y_bonus_eje_sugerido():
    ejes = _ejes_prueba()
    universo = {"vehiculos": {"energia": {"PAMP": "Pampa Energía"}, "mercado_amplio": {"SPY": "SP500"}}}
    bonos = {"AL30": {}, "GD30": {}}

    # 1. En el título "inflación" (peso 3 * 3 = 9), pero en una oración con "egos" queda anulado;
    # en la segunda oración aparece "ipc" (3 * 1 = 3) + "tasa" en resumen (2 * 1 = 2) -> total 5 >= 4.
    d1 = _doc(
        titulo="ejemplo inventado de inflación",
        resumen="Una inflamación de egos. Pero el IPC subió y la tasa bajó.",
        texto="Datos del instituto de estadística junto a AL30 y PAMP.",
    )
    res1 = clasificacion.clasificar(d1, ejes, universo=universo, bonos=bonos)
    assert [e["eje"] for e in res1["ejes"]] == ["AR-INF"]
    assert res1["ejes"][0]["puntaje"] >= 4
    assert "INDEC" in res1["entidades"]
    assert set(res1["instrumentos"]) >= {"AL30", "PAMP"}

    # 2. Oración de exclusión dentro del resumen anula la palabra "tasa" si está en la misma oración
    d_excl = _doc(
        titulo="ejemplo inventado social",
        resumen="Subió la tasa de natalidad este trimestre en la pampa.",
    )
    res_excl = clasificacion.clasificar(d_excl, ejes, universo=universo, bonos=bonos)
    assert res_excl["ejes"] == []
    # "la pampa" en minúsculas NO se confunde con PAMP
    assert "PAMP" not in res_excl["instrumentos"]

    # 3. Bonus de ejes_sugeridos (+2) empata/desempata determinísticamente
    d_sug = _doc(titulo="ejemplo inventado de mercado", resumen="Brecha estable y liquidez del Banco Central.")
    res_sug = clasificacion.clasificar(
        d_sug,
        ejes,
        ejes_sugeridos=("AR-CAM", "AR-MON"),
        universo=universo,
        bonos=bonos,
    )
    ids = [e["eje"] for e in res_sug["ejes"]]
    assert ids == ["AR-CAM", "AR-MON"]
    assert "BCRA" in res_sug["entidades"]


def test_maximo_ejes_orden_y_version_clasificador_sobre_catalogo_real():
    ejes_real = cargar_config("ejes_economicos")["ejes"]
    v1 = clasificacion.version_clasificador(ejes_real)
    v2 = clasificacion.version_clasificador(ejes_real)
    assert v1 == v2 and len(v1) >= 12

    d_multi = _doc(
        titulo="ejemplo inventado inflación IPC dólar brecha BCRA FOMC Fed",
        resumen="Tasa de política monetaria, reservas internacionales, petróleo WTI y déficit fiscal.",
    )
    res = clasificacion.clasificar(d_multi, ejes_real)
    assert 1 <= len(res["ejes"]) <= 3
    puntajes = [e["puntaje"] for e in res["ejes"]]
    assert puntajes == sorted(puntajes, reverse=True)
