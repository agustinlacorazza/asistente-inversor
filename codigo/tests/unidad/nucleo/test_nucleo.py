"""Pruebas unitarias del núcleo: errores, fechas, dinero, procedencia, formato y huella."""

from __future__ import annotations

import ast
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st
from inversor.escritorio import modo
from inversor.nucleo import dinero, errores, fechas, formato, huella, procedencia, rutas

RAIZ = Path(__file__).resolve().parents[4]
CASOS_PATH = RAIZ / "codigo" / "tests" / "datos_sinteticos" / "formato_casos.json"


class _RelojFijo:
    def __init__(self, dt: datetime) -> None:
        self._dt = dt

    def ahora(self) -> datetime:
        return self._dt


def test_jerarquia_de_errores():
    assert issubclass(errores.ErrorDatos, errores.ErrorInversor)
    assert issubclass(errores.ErrorFuente, errores.ErrorInversor)
    assert issubclass(errores.ErrorConfiguracion, errores.ErrorInversor)
    assert issubclass(errores.ErrorConfiguracion, ValueError)
    assert issubclass(errores.ErrorIA, errores.ErrorInversor)
    assert issubclass(errores.ErrorSecretos, errores.ErrorInversor)
    assert issubclass(errores.ErrorBroker, errores.ErrorInversor)
    assert issubclass(errores.LimiteViolado, errores.ErrorInversor)
    assert issubclass(errores.Conflicto, errores.ErrorInversor)


def test_fechas_usa_zoneinfo_buenos_aires_y_reloj():
    assert fechas.ZONA.key == "America/Argentina/Buenos_Aires"
    # 01:30 UTC del día 9 son las 22:30 del día 8 en Buenos Aires
    reloj = _RelojFijo(datetime(2026, 12, 9, 1, 30, tzinfo=timezone.utc))
    assert fechas.hoy_ba(reloj) == date(2026, 12, 8)
    assert fechas.ahora_utc(reloj).tzinfo == timezone.utc


def test_dias_habiles_excluye_fines_de_semana_y_feriados():
    feriados = frozenset({date(2026, 12, 8)})
    # Lunes 7 -> Miércoles 9: martes 8 es feriado, queda 1 día hábil (el miércoles 9)
    assert fechas.dias_habiles(date(2026, 12, 7), date(2026, 12, 9), feriados) == 1
    assert fechas.dias_habiles(date(2026, 12, 11), date(2026, 12, 14), feriados) == 1
    assert fechas.dias_habiles(date(2026, 12, 10), date(2026, 12, 10), feriados) == 0


@given(
    dia=st.dates(min_value=date(1990, 1, 1), max_value=date(2040, 12, 31)),
    meses=st.integers(min_value=0, max_value=60),
)
def test_propiedad_sumar_meses_conserva_mes_valido(dia: date, meses: int):
    resultado = fechas.sumar_meses(dia, meses)
    esperado_total = dia.year * 12 + (dia.month - 1) + meses
    assert resultado.year * 12 + (resultado.month - 1) == esperado_total
    assert resultado >= dia


def test_dinero_aritmetica_y_conversion():
    a = dinero.Monto(Decimal("100.125"), dinero.Moneda.USD)
    b = dinero.Monto(Decimal("50.125"), dinero.Moneda.USD)
    assert (a + b).valor == Decimal("150.250")
    assert (a - b).valor == Decimal("50.000")
    assert a.mostrar() == Decimal("100.12")  # ROUND_HALF_EVEN
    assert a.redondear_abajo(2).valor == Decimal("100.12")

    ars = dinero.Monto(Decimal("120000"), dinero.Moneda.ARS)
    with pytest.raises(errores.ErrorDatos):
        _ = a + ars
    with pytest.raises(errores.ErrorDatos):
        _ = a - ars

    proc = procedencia.Procedencia(fuente="ArgentinaDatos", referencia="dolar/ccl")
    tc = dinero.TipoDeCambio(clase=dinero.Cambio.CCL, ars_por_usd=Decimal("1200"), procedencia=proc)
    en_usd = tc.a_usd(ars)
    assert en_usd.moneda == dinero.Moneda.USD
    assert en_usd.valor == Decimal("100")
    assert tc.a_ars(en_usd).valor == Decimal("120000")
    assert dinero.cantidad_lotes(Decimal("1000"), Decimal("330"), lote=1) == 3
    assert dinero.cantidad_lotes(Decimal("999.99"), Decimal("1000"), lote=1) == 0  # ROUND_DOWN nunca compra de más


def test_formato_tabla_compartida():
    casos = json.loads(CASOS_PATH.read_text(encoding="utf-8"))
    for c in casos["numero_es"]:
        assert formato.numero_es(c["valor"], c["dec"]) == c["esperado"]
    for c in casos["pesos"]:
        assert formato.pesos(c["valor"]) == c["esperado"]
    for c in casos["dolares"]:
        assert formato.dolares(c["valor"]) == c["esperado"]
    for c in casos["pct"]:
        assert formato.pct(c["valor"], dec=c["dec"]) == c["esperado"]
    for c in casos["variacion_pct"]:
        assert formato.variacion_pct(c["valor"], dec=c["dec"]) == c["esperado"]
    for c in casos["puntos_porcentuales"]:
        assert formato.puntos_porcentuales(c["valor"]) == c["esperado"]
    for c in casos["grande"]:
        assert formato.grande(c["valor"]) == c["esperado"]
    for c in casos["fecha_corta"]:
        assert formato.fecha_corta(fechas.a_fecha(c["valor"])) == c["esperado"]
    for c in casos["fecha_numerica"]:
        assert formato.fecha_numerica(fechas.a_fecha(c["valor"])) == c["esperado"]
    for c in casos["mes_anio"]:
        assert formato.mes_anio(fechas.a_fecha(c["valor"])) == c["esperado"]


@given(x=st.one_of(st.none(), st.just(float("nan")), st.just(float("inf")), st.just(float("-inf"))))
def test_propiedad_formato_no_finitos_siempre_sd(x):
    assert formato.numero_es(x) == "s/d"
    assert formato.pct(x) == "s/d"
    assert formato.pesos(x) == "s/d"
    assert formato.dolares(x) == "s/d"


def test_rutas_y_modo_resuelven_desarrollo_instalado_y_prueba(tmp_path: Path):
    assert modo.detectar(congelado=False) == "desarrollo"
    assert modo.detectar(congelado=True, ejecutable=Path(r"C:\App\Inversor.exe"), env={}) == "instalado"
    assert modo.detectar(congelado=True, ejecutable=Path(r"C:\Tmp\InversorPrueba\Inversor.exe"), env={}) == "prueba"

    r_dev = rutas.resolver_rutas("desarrollo", env={}, home=tmp_path)
    assert r_dev.modo == "desarrollo"
    assert r_dev.iconos == rutas.RAIZ / "software" / "iconos"
    assert r_dev.descargas == tmp_path / "Downloads" / "Inversor"
    assert r_dev.local == r_dev.datos / "local"

    r_inst = rutas.resolver_rutas(
        "instalado",
        env={"LOCALAPPDATA": str(tmp_path / "local"), "APPDATA": str(tmp_path / "roaming")},
        home=tmp_path,
        programa_dir=tmp_path / "prog",
    )
    assert r_inst.local == tmp_path / "local" / "Inversor"
    assert r_inst.datos == tmp_path / "roaming" / "Inversor"
    assert r_inst.informes == tmp_path / "roaming" / "Inversor" / "informes"
    assert len(r_inst.huella_datos) == 12


def test_huella_json_determinista():
    a = {"b": 2, "a": 1.5}
    b = {"a": 1.5, "b": 2}
    assert huella.huella_json(a) == huella.huella_json(b)
    assert len(huella.huella_json(a)) == 64


def test_sin_datetime_now_ni_offset_fijo_fuera_de_fechas_y_adaptadores():
    inversor_dir = RAIZ / "codigo" / "inversor"
    prohibidos = []
    for archivo in sorted(inversor_dir.rglob("*.py")):
        rel = archivo.relative_to(inversor_dir).as_posix()
        if rel == "nucleo/fechas.py" or rel.startswith("adaptadores/"):
            continue
        texto = archivo.read_text(encoding="utf-8")
        if "hours=-3" in texto:
            prohibidos.append(f"{rel}: usa timedelta(hours=-3)")
        arbol = ast.parse(texto, filename=str(archivo))
        for nodo in ast.walk(arbol):
            if (
                isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Attribute)
                and nodo.func.attr == "now"
                and isinstance(nodo.func.value, ast.Name)
                and nodo.func.value.id == "datetime"
            ):
                prohibidos.append(f"{rel}: llama datetime.now()")
    assert not prohibidos, "\n".join(prohibidos)
