"""Pruebas de agrupación en historias, relevancia determinista y descarte `sin_eje` (E25, `15/02` §2-§4)."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

from hypothesis import given
from hypothesis import strategies as st
from inversor.dominio.observatorio.clasificacion import clasificar
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.dominio.observatorio.historias import agrupar_historias
from inversor.nucleo.fechas import ZONA


def _doc_dict(
    doc_id: int,
    *,
    fuente: str,
    titulo: str,
    resumen: str,
    fecha: datetime,
    ejes: list[dict],
    oficial: bool = False,
    instrumentos: list[str] | None = None,
) -> dict:
    url = f"https://{fuente}.test/n-{doc_id}"
    return {
        "id": doc_id,
        "fuente": fuente,
        "origen": "feed",
        "url": url,
        "url_segura": True,
        "huella_url": hashlib.sha256(url.encode("utf-8")).hexdigest(),
        "titulo": titulo,
        "resumen": resumen,
        "texto": None,
        "idioma": "es",
        "ambito": "nacional",
        "oficial": oficial,
        "publicado": fecha.isoformat(timespec="seconds"),
        "obtenido": (fecha + timedelta(minutes=5)).isoformat(timespec="seconds"),
        "marcas": [],
        "huella_contenido": construir_huella_contenido(titulo, resumen, None),
        "ejes": ejes,
        "instrumentos": instrumentos or [],
        "entidades": [],
    }


def _cfg_defecto() -> dict:
    return {
        "historias": {"ventana_horas": 72, "jaccard_minimo": 0.5},
        "relevancia": {
            "oficial": 3,
            "fuentes_tope": 4,
            "instrumento": 2,
            "eje_fuerte": 2,
            "recencia_max": 3,
            "recencia_vida_media_dias": 7,
        },
        "clasificacion": {"umbral_eje": 4},
    }


@given(orden=st.permutations([0, 1, 2, 3, 4, 5]))
def test_agrupar_historias_invariante_a_permutaciones(orden: list[int]):
    t0 = datetime(2026, 12, 5, 12, 0, tzinfo=ZONA)
    docs_base = [
        _doc_dict(
            1,
            fuente="bcra_test",
            titulo="ejemplo inventado bcra anuncia licitacion letras liquidez",
            resumen="Licitacion letras liquidez pesos banco central.",
            fecha=t0,
            ejes=[{"eje": "AR-MON", "puntaje": 9}],
            oficial=True,
        ),
        _doc_dict(
            2,
            fuente="medio_a",
            titulo="bcra anuncia licitacion letras liquidez pesos hoy",
            resumen="Licitacion letras liquidez pesos banco central.",
            fecha=t0 + timedelta(hours=12),
            ejes=[{"eje": "AR-MON", "puntaje": 6}],
            instrumentos=["AL30"],
        ),
        _doc_dict(
            3,
            fuente="medio_b",
            titulo="licitacion letras liquidez bcra genera baja tasa",
            resumen="Licitacion letras liquidez pesos banco central.",
            fecha=t0 + timedelta(hours=36),
            ejes=[{"eje": "AR-MON", "puntaje": 5}],
        ),
        _doc_dict(
            4,
            fuente="medio_c",
            titulo="inflacion alimentos indumentaria suba mensual diciembre",
            resumen="Precios minoristas consumo masivo supermercados.",
            fecha=t0 + timedelta(hours=10),
            ejes=[{"eje": "AR-INF", "puntaje": 5}],
        ),
        _doc_dict(
            5,
            fuente="medio_d",
            titulo="ejemplo inventado inflacion dolar paralelo sube brecha",
            resumen="Tipo de cambio financiero brecha diciembre.",
            fecha=t0 + timedelta(hours=20),
            ejes=[{"eje": "AR-CAM", "puntaje": 4}],
        ),
        _doc_dict(
            6,
            fuente="medio_e",
            titulo="bcra anuncia licitacion letras liquidez pesos semana pasada",
            resumen="Licitacion letras liquidez pesos banco central.",
            fecha=t0 - timedelta(hours=96),  # > 72h antes: no debe unirse al cluster 1-3
            ejes=[{"eje": "AR-MON", "puntaje": 5}],
        ),
    ]
    permutados = [docs_base[i] for i in orden]
    ref_dt = t0 + timedelta(hours=48)
    historias_ref = agrupar_historias(docs_base, observatorio_cfg=_cfg_defecto(), hasta_dt=ref_dt)
    historias_perm = agrupar_historias(permutados, observatorio_cfg=_cfg_defecto(), hasta_dt=ref_dt)

    firma_ref = [(h["eje"], h["titulo"], h["relevancia"], [d["id"] for d in h["documentos"]]) for h in historias_ref]
    firma_perm = [(h["eje"], h["titulo"], h["relevancia"], [d["id"] for d in h["documentos"]]) for h in historias_perm]
    assert firma_perm == firma_ref


def test_bordes_ventana_72h_jaccard_eje_y_puntaje_relevancia():
    t0 = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    docs = [
        _doc_dict(
            10,
            fuente="fed_prensa",
            titulo="ejemplo inventado reserva federal mantiene tasas de interes",
            resumen="Comunicado oficial sobre tasas de referencia globales.",
            fecha=t0,
            ejes=[{"eje": "MU-FED", "puntaje": 10}],
            oficial=True,
            instrumentos=["SPY"],
        ),
        _doc_dict(
            11,
            fuente="medio_x",
            titulo="reserva federal mantiene tasas de interes sin cambios",
            resumen="Comunicado oficial sobre tasas de referencia globales.",
            fecha=t0 + timedelta(hours=72),
            ejes=[{"eje": "MU-FED", "puntaje": 6}],
        ),
        _doc_dict(
            12,
            fuente="medio_y",
            titulo="reserva federal mantiene tasas de interes hace dias",
            resumen="Comunicado oficial sobre tasas de referencia globales.",
            fecha=t0 + timedelta(hours=145),  # > 72h despues del doc 11
            ejes=[{"eje": "MU-FED", "puntaje": 5}],
        ),
        _doc_dict(
            13,
            fuente="medio_z",
            titulo="reserva federal mantiene tasas de interes sin cambios",
            resumen="Comunicado oficial sobre tasas de referencia globales.",
            fecha=t0 + timedelta(hours=5),
            ejes=[{"eje": "AR-CAM", "puntaje": 5}],  # eje distinto -> no se fusiona con MU-FED
        ),
    ]
    historias = agrupar_historias(docs, observatorio_cfg=_cfg_defecto(), hasta_dt=t0 + timedelta(hours=150))
    fed_h = [h for h in historias if h["eje"] == "MU-FED"]
    assert len(fed_h) == 2
    principal = fed_h[0]
    assert {d["id"] for d in principal["documentos"]} == {10, 11}
    assert principal["oficial"] is True
    assert principal["fuentes_unicas"] == 2
    assert principal["relevancia"] > fed_h[1]["relevancia"]


def test_clasificacion_marca_sin_eje_solo_en_medios():
    titulo = "ejemplo inventado festival cultural de verano en la costa"
    resumen = "Nota de turismo y espectaculos sin vinculacion economica."
    h_url = hashlib.sha256(b"https://medio.test/n1").hexdigest()
    doc_medio = DocumentoNormalizado(
        fuente="medio_test",
        origen="feed",
        url="https://medio.test/n1",
        url_segura=True,
        huella_url=h_url,
        titulo=titulo,
        resumen=resumen,
        texto=None,
        idioma="es",
        ambito="nacional",
        oficial=False,
        publicado=datetime(2026, 12, 8, 12, 0, tzinfo=ZONA),
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, resumen, None),
    )
    doc_oficial = DocumentoNormalizado(
        fuente="bcra_test",
        origen="feed",
        url="https://oficial.test/n1",
        url_segura=True,
        huella_url=h_url,
        titulo=titulo,
        resumen=resumen,
        texto=None,
        idioma="es",
        ambito="nacional",
        oficial=True,
        publicado=datetime(2026, 12, 8, 12, 0, tzinfo=ZONA),
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, resumen, None),
    )
    res_medio = clasificar(doc_medio, [])
    res_oficial = clasificar(doc_oficial, [])
    assert res_medio["ejes"] == []
    assert res_medio["sin_eje"] is True
    assert res_oficial["ejes"] == []
    assert res_oficial["sin_eje"] is False
