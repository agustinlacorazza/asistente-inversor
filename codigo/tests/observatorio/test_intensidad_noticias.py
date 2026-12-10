"""Pruebas de intensidad por eje y propiedad anti-lookahead (E25, `15/02` §3, `15/05` §5.2)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from hypothesis import given
from hypothesis import strategies as st
from inversor.dominio.observatorio.intensidad import calcular_intensidad


def _doc(eid: str, dt: datetime, *, obtenido: datetime | None = None) -> dict:
    return {
        "ejes": [{"eje": eid, "puntaje": 5}],
        "publicado": dt.isoformat(timespec="seconds"),
        "obtenido": (obtenido or dt).isoformat(timespec="seconds"),
    }


def _cfg() -> dict:
    return {"intensidad": {"semanas_base": 12, "semanas_minimas": 4, "baja": 0.6, "alta": 1.5}}


def test_intensidad_sin_referencia_baja_normal_y_alta():
    hasta = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)
    desde = hasta - timedelta(days=7)

    # Menos de 4 semanas de historia previa -> sin_referencia
    pocos = [
        _doc("AR-INF", desde - timedelta(days=10)),
        _doc("AR-INF", hasta - timedelta(days=1)),
    ]
    res_poco = calcular_intensidad(pocos, ejes=["AR-INF"], desde_dt=desde, hasta_dt=hasta, observatorio_cfg=_cfg())
    assert res_poco["AR-INF"]["nivel"] == "sin_referencia"

    # Base de 6 semanas con 2 docs/semana (= 12 docs)
    base_docs = [_doc("AR-MON", desde - timedelta(days=w * 7 + d + 1)) for w in range(6) for d in (0, 2)]

    # Actual: 4 docs en 1 semana -> ratio 2.0 > 1.5 -> alta
    res_alta = calcular_intensidad(
        [*base_docs, *[_doc("AR-MON", hasta - timedelta(hours=i + 1)) for i in range(4)]],
        ejes=["AR-MON"],
        desde_dt=desde,
        hasta_dt=hasta,
        observatorio_cfg=_cfg(),
    )
    assert res_alta["AR-MON"]["nivel"] == "alta"

    # Actual: 2 docs en 1 semana -> ratio 1.0 -> normal
    res_normal = calcular_intensidad(
        [*base_docs, _doc("AR-MON", hasta - timedelta(days=1)), _doc("AR-MON", hasta - timedelta(days=2))],
        ejes=["AR-MON"],
        desde_dt=desde,
        hasta_dt=hasta,
        observatorio_cfg=_cfg(),
    )
    assert res_normal["AR-MON"]["nivel"] == "normal"

    # Actual: 1 doc en 1 semana -> ratio 0.5 < 0.6 -> baja
    res_baja = calcular_intensidad(
        [*base_docs, _doc("AR-MON", hasta - timedelta(days=1))],
        ejes=["AR-MON"],
        desde_dt=desde,
        hasta_dt=hasta,
        observatorio_cfg=_cfg(),
    )
    assert res_baja["AR-MON"]["nivel"] == "baja"


@given(extras=st.integers(min_value=1, max_value=20))
def test_propiedad_anti_lookahead_documentos_futuros_no_cambian_intensidad(extras: int):
    hasta = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)
    desde = hasta - timedelta(days=7)
    base = [_doc("AR-DEU", desde - timedelta(days=w * 7 + 1)) for w in range(5)]
    base.append(_doc("AR-DEU", hasta - timedelta(days=2)))

    futuros = [
        _doc(
            "AR-DEU",
            hasta + timedelta(seconds=i + 1),
            obtenido=hasta + timedelta(seconds=i + 1),
        )
        for i in range(extras)
    ]
    # También documento con publicado <= hasta pero obtenido > hasta (trampa)
    futuros.append(_doc("AR-DEU", hasta - timedelta(hours=1), obtenido=hasta + timedelta(hours=1)))

    sin_futuro = calcular_intensidad(base, ejes=["AR-DEU"], desde_dt=desde, hasta_dt=hasta, observatorio_cfg=_cfg())
    con_futuro = calcular_intensidad(
        [*base, *futuros], ejes=["AR-DEU"], desde_dt=desde, hasta_dt=hasta, observatorio_cfg=_cfg()
    )
    assert con_futuro == sin_futuro
