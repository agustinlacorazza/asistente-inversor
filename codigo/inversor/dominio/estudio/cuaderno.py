"""Cuaderno de datos del estudio económico: marcas `{{est.*}}` con valor, fecha y fuente, listas para citar.

Sin datos no hay profundidad: el cuaderno calcula, para cada indicador, su nivel, variaciones, posición histórica,
desvío, tendencia y quiebre, y los derivados (tasa real, brecha, carry, breakeven, tipo de cambio real…). Todo lo que
no se puede calcular queda como faltante: nunca se rellena."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, NamedTuple

from inversor.dominio.estudio import derivados as der
from inversor.dominio.estudio.estadisticas import Serie, estadisticas, variacion_dias
from inversor.nucleo.formato import fecha_numerica, numero_es

PATRON_MARCA = re.compile(r"\{\{\s*(est\.[A-Za-z0-9_.]+)\s*\}\}")


class Indicador(NamedTuple):
    id: str
    serie: str
    nombre: str
    unidad: str
    fuente: str
    tipo: str  # nivel | tasa | flujo_pct
    dec: int = 1


INDICADORES: tuple[Indicador, ...] = (
    Indicador(
        "ar.inflacion", "bcra:inflacion_mensual", "Inflación mensual (INDEC)", "% mensual", "BCRA", "flujo_pct", 1
    ),
    Indicador("ar.inflacion_anual", "bcra:inflacion_anual", "Inflación interanual", "% i.a.", "BCRA", "tasa", 1),
    Indicador("ar.rem", "bcra:rem_12m", "Inflación esperada a 12 meses (REM)", "%", "BCRA", "tasa", 1),
    Indicador("ar.badlar", "bcra:badlar", "Tasa BADLAR", "% TNA", "BCRA", "tasa", 1),
    Indicador("ar.tamar", "bcra:tamar", "Tasa TAMAR", "% TNA", "BCRA", "tasa", 1),
    Indicador("ar.plazo_fijo", "bcra:plazo_fijo", "Depósitos a 30 días", "% TNA", "BCRA", "tasa", 1),
    Indicador("ar.reservas", "bcra:reservas", "Reservas internacionales", "millones US$", "BCRA", "nivel", 0),
    Indicador("ar.base_monetaria", "bcra:base_monetaria", "Base monetaria", "millones $", "BCRA", "nivel", 0),
    Indicador("ar.mayorista", "bcra:mayorista", "Dólar mayorista", "$", "BCRA", "nivel", 1),
    Indicador("ar.cer", "bcra:cer", "CER", "índice", "BCRA", "nivel", 2),
    Indicador("ar.banda_inferior", "bcra:banda_inferior", "Banda cambiaria: piso", "$", "BCRA", "nivel", 0),
    Indicador("ar.banda_superior", "bcra:banda_superior", "Banda cambiaria: techo", "$", "BCRA", "nivel", 0),
    Indicador("ar.ccl", "dolar:ccl", "Dólar CCL", "$", "ArgentinaDatos", "nivel", 0),
    Indicador("ar.mep", "dolar:mep", "Dólar MEP", "$", "ArgentinaDatos", "nivel", 0),
    Indicador("ar.oficial", "dolar:oficial", "Dólar oficial", "$", "ArgentinaDatos", "nivel", 0),
    Indicador("ar.riesgo", "riesgo_pais", "Riesgo país", "puntos", "ArgentinaDatos", "nivel", 0),
    Indicador("ar.emae", "macro:emae", "Actividad económica (EMAE)", "índice", "datos.gob.ar (INDEC)", "nivel", 1),
    Indicador("ar.ipc", "macro:ipc_nacional", "IPC nacional", "índice", "datos.gob.ar (INDEC)", "nivel", 1),
    Indicador("ar.desempleo", "macro:desempleo", "Desocupación", "%", "datos.gob.ar (INDEC)", "tasa", 1),
    Indicador("mundo.cpi_eeuu", "macro:cpi_eeuu", "IPC de EE. UU.", "índice", "BLS", "nivel", 1),
    Indicador("mundo.t10", "px:^TNX", "Tesoro EE. UU. 10 años", "%", "Yahoo Finance", "tasa", 2),
    Indicador("mundo.t3m", "px:^IRX", "Tesoro EE. UU. 3 meses", "%", "Yahoo Finance", "tasa", 2),
    Indicador("mundo.vix", "px:^VIX", "Volatilidad (VIX)", "puntos", "Yahoo Finance", "nivel", 1),
    Indicador("mundo.dxy", "px:DX-Y.NYB", "Índice dólar (DXY)", "puntos", "Yahoo Finance", "nivel", 1),
    Indicador("mundo.wti", "px:CL=F", "Petróleo WTI", "US$/barril", "Yahoo Finance", "nivel", 1),
    Indicador("mundo.brent", "px:BZ=F", "Petróleo Brent", "US$/barril", "Yahoo Finance", "nivel", 1),
    Indicador("mundo.sp500", "px:SPY", "S&P 500 (SPY)", "US$", "Yahoo Finance", "nivel", 1),
    Indicador("mundo.emergentes", "px:EMB", "Deuda emergente en US$ (EMB)", "US$", "Yahoo Finance", "nivel", 1),
)


@dataclass(frozen=True)
class Hecho:
    marca: str
    texto: str
    valor: float | None
    unidad: str
    fecha: date | None
    fuente: str


@dataclass
class Cuaderno:
    hechos: dict[str, Hecho] = field(default_factory=dict)
    faltantes: list[str] = field(default_factory=list)

    def para_prompt(self) -> list[str]:
        """Una línea por marca: `marca = texto (fuente, fecha)`. Solo datos de mercado, nunca de la persona."""
        return [
            f"{h.marca} = {h.texto}" + (f" ({h.fuente}, {fecha_numerica(h.fecha)})" if h.fecha else f" ({h.fuente})")
            for h in self.hechos.values()
        ]


def _con_signo(v: float, dec: int = 1) -> str:
    return ("+" if v > 0 else "") + numero_es(v, dec)


def _agregar(c: Cuaderno, i: Indicador, serie: Serie) -> None:
    est = estadisticas(serie, tipo=i.tipo)
    base = f"est.{i.id}"
    fecha = est["fecha"]
    unidad_var = "pp" if i.tipo == "tasa" else "%"
    for nombre, valor in est.items():
        if valor is None or nombre == "fecha":
            continue
        if nombre == "valor":
            texto = f"{numero_es(valor, i.dec)} {i.unidad}"
            unidad = i.unidad
        elif nombre in {"mes", "anual", "tri_anualizada"}:
            texto = f"{_con_signo(valor)} {unidad_var}" + (" anualizado" if nombre == "tri_anualizada" else "")
            unidad = unidad_var
        elif nombre.startswith("percentil"):
            texto = f"percentil {numero_es(valor, 0)} de los últimos {nombre[-2]} años"
            unidad = "percentil"
        elif nombre == "z_1a":
            texto = f"{_con_signo(valor, 2)} desvíos de su media de 12 meses"
            unidad = "desvíos"
        elif nombre == "acelera":
            texto = "acelera" if valor else "no acelera"
            unidad = ""
            valor = 1.0 if valor else 0.0
        elif nombre == "quiebre":
            texto = "salto fuera de lo habitual" if valor else "sin saltos"
            unidad = ""
            valor = 1.0 if valor else 0.0
        else:
            texto, unidad, valor = str(valor), "", None
        c.hechos[f"{base}.{nombre}"] = Hecho(f"{base}.{nombre}", texto, valor, unidad, fecha, i.fuente)
    c.hechos[f"{base}.fecha"] = Hecho(f"{base}.fecha", fecha_numerica(fecha), None, "fecha", fecha, i.fuente)


def _derivado(c: Cuaderno, nombre: str, valor: float | None, texto: str, unidad: str, fecha: date | None, fuente: str):
    if valor is None:
        return
    marca = f"est.deriv.{nombre}"
    c.hechos[marca] = Hecho(marca, texto, valor, unidad, fecha, fuente)


def _ultimo(series: dict[str, Serie], clave: str) -> float | None:
    s = series.get(clave)
    return s[-1][1] if s else None


def _fecha_ultima(series: dict[str, Serie], clave: str) -> date | None:
    s = series.get(clave)
    return s[-1][0] if s else None


def armar_cuaderno(
    series: dict[str, Serie],
    hoy: date,
    *,
    letras: list[dict[str, Any]] | None = None,
    bonos_cer: dict[str, Any] | None = None,
) -> Cuaderno:
    """Las marcas del cuaderno a partir de las series guardadas (`nombre_en_la_base -> [(fecha, valor)]`)."""
    c = Cuaderno()
    series = {k: sorted(v) for k, v in series.items() if v}
    for i in INDICADORES:
        if i.serie in series:
            _agregar(c, i, series[i.serie])
        else:
            c.faltantes.append(i.id)
    tasa = _ultimo(series, "bcra:badlar")
    f_tasa = _fecha_ultima(series, "bcra:badlar")
    real = der.tasa_real_ex_ante(tasa, _ultimo(series, "bcra:rem_12m"))
    _derivado(c, "tasa_real_ex_ante", real, f"{_con_signo(real or 0)} % anual real", "% real", f_tasa, "BCRA")
    ex_post = der.tasa_real_ex_post(tasa, _ultimo(series, "bcra:inflacion_mensual"))
    _derivado(
        c, "tasa_real_ex_post", ex_post, f"{_con_signo(ex_post or 0, 2)} % real en el mes", "% real", f_tasa, "BCRA"
    )
    for nombre, libre in (("brecha_ccl", "dolar:ccl"), ("brecha_mep", "dolar:mep")):
        par = der.valores_cercanos(series.get(libre, []), series.get("dolar:oficial", []))
        brecha = der.brecha_pct(*par) if par else None
        _derivado(
            c,
            nombre,
            brecha,
            f"{_con_signo(brecha or 0)} % sobre el oficial",
            "%",
            _fecha_ultima(series, libre),
            "ArgentinaDatos",
        )
    ccl = series.get("dolar:ccl", [])
    hace_mes = None
    if len(ccl) >= 2:
        hace_mes = variacion_dias(ccl, 30)
    if tasa is not None and hace_mes is not None:
        carry = der.carry_usd_pct(tasa, 1 + hace_mes / 100, 1.0)
        _derivado(
            c,
            "carry_usd",
            carry,
            f"{_con_signo(carry or 0, 2)} % en dólares en el mes",
            "%",
            f_tasa,
            "BCRA / ArgentinaDatos",
        )
    tce = der.tipo_de_cambio_real_12m_pct(ccl, series.get("macro:cpi_eeuu", []), series.get("macro:ipc_nacional", []))
    _derivado(
        c,
        "tipo_de_cambio_real_12m",
        tce,
        f"{_con_signo(tce or 0)} % en 12 meses (negativo = apreciación real)",
        "%",
        _fecha_ultima(series, "macro:ipc_nacional"),
        "BLS / INDEC / ArgentinaDatos",
    )
    if tce is None:
        c.faltantes.append("deriv.tipo_de_cambio_real_12m")
    riesgo_3m = variacion_dias(series.get("riesgo_pais", []), 91)
    emb_3m = variacion_dias(series.get("px:EMB", []), 91)
    rel = der.riesgo_menos_emergentes(riesgo_3m, emb_3m)
    _derivado(
        c,
        "riesgo_menos_emergentes_3m",
        rel,
        f"{_con_signo(rel or 0)} puntos (riesgo país 3 m + EMB 3 m)",
        "puntos",
        _fecha_ultima(series, "riesgo_pais"),
        "ArgentinaDatos / Yahoo Finance",
    )
    ti = der.terminos_intercambio_aprox(
        variacion_dias(series.get("px:CL=F", []), 91), variacion_dias(series.get("px:DX-Y.NYB", []), 91)
    )
    _derivado(
        c,
        "terminos_intercambio_3m",
        ti,
        f"{_con_signo(ti or 0)} % (petróleo frente al dólar global, aprox.)",
        "%",
        _fecha_ultima(series, "px:CL=F"),
        "Yahoo Finance",
    )
    _instrumentos(c, letras, bonos_cer)
    return c


def _fecha_iso(texto: Any) -> date | None:
    try:
        return date.fromisoformat(str(texto)[:10])
    except ValueError:
        return None


def _instrumentos(c: Cuaderno, letras: list[dict[str, Any]] | None, bonos_cer: dict[str, Any] | None) -> None:
    if not letras:
        return
    liquidez = der.liquidez_letras_ars(letras)
    _derivado(
        c,
        "liquidez_letras_ars",
        liquidez,
        f"{numero_es((liquidez or 0) / 1e9, 1)} mil millones de $ operados",
        "$",
        None,
        "ArgentinaDatos",
    )
    nominales = [(f, float(x["tea"]) * 100) for x in letras if (f := _fecha_iso(x.get("vence"))) and x.get("tea")]
    reales = [
        (f, float(b["tirPorcentaje"]))
        for b in (bonos_cer or {}).get("bonos", [])
        if (f := _fecha_iso(b.get("fechaVencimiento"))) and b.get("tirPorcentaje") and f > date.today()
    ]
    be = der.breakeven_pct(nominales, reales)
    _derivado(
        c,
        "breakeven_inflacion",
        be,
        f"{numero_es(be or 0)} % anual implícita en letras frente a bonos CER",
        "%",
        None,
        "ArgentinaDatos",
    )


def sustituir_marcas(texto: str, cuaderno: Cuaderno) -> tuple[str, list[str]]:
    """Reemplaza cada `{{est.*}}` por el texto del hecho; las que no existen quedan como `s/d` y se devuelven."""
    desconocidas: list[str] = []

    def _cambiar(m: re.Match[str]) -> str:
        hecho = cuaderno.hechos.get(m.group(1))
        if hecho is None:
            desconocidas.append(m.group(1))
            return "s/d"
        return hecho.texto

    return PATRON_MARCA.sub(_cambiar, texto), desconocidas
