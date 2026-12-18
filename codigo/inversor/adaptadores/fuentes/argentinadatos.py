"""Clientes de ArgentinaDatos (riesgo país, dólar, letras, bonos CER, plazos fijos, FCI y feriados)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from pydantic import BaseModel, ConfigDict, TypeAdapter, model_validator

from inversor.adaptadores.fuentes.http import ClienteHttp, ErrorFuente, pedir
from inversor.nucleo.fechas import a_fecha

ARGENTINADATOS = "https://api.argentinadatos.com/v1"
CATEGORIAS_FCI = ("mercadoDinero", "rentaFija", "rentaVariable", "rentaMixta")


class _RiesgoPaisItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    fecha: str
    valor: float


class _DolarHistoricoItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    fecha: str
    venta: float | None = None


class _LetraItem(BaseModel):
    """Una letra. El formato viejo traía `simbolo`; el actual trae `ticker`."""

    model_config = ConfigDict(extra="ignore")
    ticker: str | None = None
    simbolo: str | None = None

    @model_validator(mode="after")
    def _con_nombre(self) -> _LetraItem:
        if not (self.ticker or self.simbolo):
            raise ValueError("la letra no trae ticker")
        return self


class _LetrasObjeto(BaseModel):
    """Formato actual de /finanzas/letras: un objeto con la fecha y la lista."""

    model_config = ConfigDict(extra="ignore")
    fechaActualizacion: str | None = None
    letras: list[_LetraItem]


class _BonoCerItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    ticker: str
    precioArs: float | None = None
    tirPorcentaje: float | None = None
    fechaVencimiento: str | None = None
    volumen: float | None = None


class _BonosCerObjeto(BaseModel):
    """/finanzas/bonos-cer: un objeto con la fecha y la lista de bonos soberanos ajustados por CER."""

    model_config = ConfigDict(extra="ignore")
    fechaActualizacion: str | None = None
    bonos: list[_BonoCerItem]


class _PlazoFijoItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    entidad: str
    tnaClientes: float | None = None


class _FciItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    fondo: str
    vcp: float | None = None
    patrimonio: float | None = None
    fecha: str | None = None


class _FeriadoItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    fecha: str
    tipo: str | None = None
    nombre: str = ""
    motivo: str | None = None


_ADAPTADOR_RIESGO = TypeAdapter(list[_RiesgoPaisItem])
_ADAPTADOR_DOLAR = TypeAdapter(list[_DolarHistoricoItem])
_ADAPTADOR_LETRAS = TypeAdapter(list[_LetraItem])


def _validar_letras(datos: Any) -> Any:
    """Acepta el objeto actual y la lista vieja."""
    if isinstance(datos, dict):
        return _LetrasObjeto.model_validate(datos)
    return _ADAPTADOR_LETRAS.validate_python(datos)


def _validar_bonos_cer(datos: Any) -> Any:
    return _BonosCerObjeto.model_validate(datos)


_ADAPTADOR_PF = TypeAdapter(list[_PlazoFijoItem])
_ADAPTADOR_FCI = TypeAdapter(list[_FciItem])
_ADAPTADOR_FERIADOS = TypeAdapter(list[_FeriadoItem])


def riesgo_pais(
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[tuple[date, float]]:
    filas = pedir(
        f"{ARGENTINADATOS}/finanzas/indices/riesgo-pais",
        viejos=viejos,
        cliente=cliente,
        fuente="ArgentinaDatos",
        validador=_ADAPTADOR_RIESGO.validate_python,
    )
    return sorted((a_fecha(f["fecha"]), float(f["valor"])) for f in filas)


def dolar_historico(
    casa: str,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[tuple[date, float]]:
    filas = pedir(
        f"{ARGENTINADATOS}/cotizaciones/dolares/{casa}",
        viejos=viejos,
        cliente=cliente,
        fuente="ArgentinaDatos",
        validador=_ADAPTADOR_DOLAR.validate_python,
    )
    return sorted((a_fecha(f["fecha"]), float(f["venta"])) for f in filas if f.get("venta"))


def letras(
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> dict[str, Any]:
    """{"fechaActualizacion", "letras": [...]}: lo que espera `pesos_desde_datos`."""
    datos = pedir(
        f"{ARGENTINADATOS}/finanzas/letras",
        viejos=viejos,
        cliente=cliente,
        fuente="ArgentinaDatos",
        validador=_validar_letras,
    )
    if isinstance(datos, dict):
        return datos
    return {"fechaActualizacion": None, "letras": list(datos)}


def bonos_cer(
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> dict[str, Any]:
    """{"fechaActualizacion", "bonos": [...]}: precio, TIR (real, sobre CER), vencimiento y volumen nominal."""
    return pedir(
        f"{ARGENTINADATOS}/finanzas/bonos-cer",
        viejos=viejos,
        cliente=cliente,
        fuente="ArgentinaDatos",
        validador=_validar_bonos_cer,
    )


def plazos_fijos(
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[dict[str, Any]]:
    filas = pedir(
        f"{ARGENTINADATOS}/finanzas/tasas/plazoFijo",
        viejos=viejos,
        cliente=cliente,
        fuente="ArgentinaDatos",
        validador=_ADAPTADOR_PF.validate_python,
    )
    return [{"entidad": f["entidad"], "tna": f["tnaClientes"]} for f in filas if f.get("tnaClientes")]


def fci(
    fecha: str | date = "ultimo",
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> dict[str, dict[str, Any]]:
    """{fondo: {categoria, vcp, patrimonio, fecha}}. La fuente publica el valor cada 1.000 cuotapartes."""
    salida: dict[str, dict[str, Any]] = {}
    ruta = fecha if isinstance(fecha, str) else f"{fecha:%Y/%m/%d}"
    for categoria in CATEGORIAS_FCI:
        try:
            filas = pedir(
                f"{ARGENTINADATOS}/finanzas/fci/{categoria}/{ruta}",
                intentos=1,
                viejos=viejos,
                cliente=cliente,
                fuente="ArgentinaDatos",
                validador=_ADAPTADOR_FCI.validate_python,
            )
        except ErrorFuente:
            continue
        for f in filas:
            if f.get("vcp"):
                salida[f["fondo"]] = {
                    "categoria": categoria,
                    "vcp": f["vcp"],
                    "patrimonio": f.get("patrimonio") or 0,
                    "fecha": f.get("fecha"),
                }
    return salida


def fci_cerca_de(
    dia: date,
    nombres: set[str],
    atras: int = 16,
    adelante: int = 7,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> dict[str, dict[str, Any]]:
    """Valor de cada fondo en la fecha más cercana a `dia`. La fuente tiene días incompletos."""
    hallados: dict[str, dict[str, Any]] = {}
    falta = set(nombres)
    for salto in [*range(0, -atras - 1, -1), *range(1, adelante + 1)]:
        d = dia + timedelta(days=salto)
        if d.weekday() >= 5:
            continue
        for nombre, datos in fci(d, viejos=viejos, cliente=cliente).items():
            if nombre in falta:
                hallados[nombre] = {**datos, "fecha": d.isoformat()}
                falta.discard(nombre)
        if not falta:
            break
    return hallados


def feriados(
    anio: int,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[tuple[str, str]]:
    """Feriados nacionales de Argentina para un año dado."""
    filas = pedir(
        f"{ARGENTINADATOS}/feriados/{int(anio)}",
        viejos=viejos,
        cliente=cliente,
        fuente="ArgentinaDatos",
        validador=_ADAPTADOR_FERIADOS.validate_python,
    )
    return [
        (a_fecha(f["fecha"]).isoformat(), str(f.get("nombre") or f.get("motivo") or f.get("tipo") or "Feriado"))
        for f in filas
    ]
