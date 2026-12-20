"""Validación de una tarifa leída de la página de un broker (G25, B4). Puro, sin E/S.

Reglas (`g24_casos_economista.md` §3 y OG-10):

- Un porcentaje tiene que estar entre 0 y 3 %; un mínimo en pesos no puede ser negativo. Si no, la lectura se
  **rechaza**: se guarda con su motivo y no se usa.
- Una **comisión** mayor que 0 y menor que 0,01 % es casi seguro un error de escala (se leyó la fracción 0,005 en
  lugar del porcentaje 0,5): se guarda y se **retiene**. No aplica a los derechos de mercado (las letras valen 0,001 %).
- Contra la **última tarifa aceptada**: si una cifra cambia más de 50 % (en cualquier sentido; desde 0 es un cambio
  grande), si cambia una bandera de IVA o de derechos, o si desaparece algo que antes estaba, la lectura se guarda pero
  **no se usa**: se conserva la anterior hasta que la persona la confirme. El límite exacto de 50 % no se supera.
- Con un tramo por volumen se compara y se usa el de menor volumen (`comision_menor_volumen`).

La antigüedad (30 y 180 días) y la vigencia futura no se juzgan acá: dependen de la fecha de hoy y se resuelven al
elegir la tarifa vigente (`tarifario_motor`). Los 30 y 180 días son una propuesta del Economista (V5-130).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from inversor.dominio.costos.tarifa_modelos import (
    ETIQUETA_TIPO,
    TarifaBroker,
    TarifaInstrumento,
    comision_menor_volumen,
)

PCT_MAX = Decimal("3")
ESCALA_MINIMA_COMISION = Decimal("0.01")
CAMBIO_MAXIMO = Decimal("0.5")
DIAS_TARIFA_VIEJA = 30
DIAS_TARIFA_VENCIDA = 180

VALIDA = "valida"
CONFIRMADA = "confirmada"
RETENIDA_CAMBIO = "retenida_cambio"
RETENIDA_ESCALA = "retenida_escala"
RECHAZADA = "rechazada"
SIN_DATO = "sin_dato"
ERROR = "error"
ACEPTADAS = (VALIDA, CONFIRMADA)  # las que el motor puede usar
RETENIDAS = (RETENIDA_CAMBIO, RETENIDA_ESCALA)  # esperan a que la persona las confirme

_SIN_DATO_TEXTOS = frozenset({"", "s/d", "sd", "n/d", "-", "—", "null", "none", "nan", "n/a"})
_NUMERO = re.compile(r"-?\d+(?:[.,]\d+)?")


@dataclass(frozen=True, slots=True)
class Hallazgo:
    """Algo que la validación encontró. `bloquea` = impide usar la lectura."""

    codigo: (
        str  # fuera_de_rango | minimo_negativo | escala | cambio_grande | cambio_bandera | desaparece | comision_cero
    )
    tipo: str  # tipo de instrumento, o `derechos`
    campo: str
    anterior: str | None
    nuevo: str | None
    detalle: str
    bloquea: bool = True

    def a_dict(self) -> dict[str, Any]:
        return {
            "codigo": self.codigo,
            "tipo": self.tipo,
            "campo": self.campo,
            "anterior": self.anterior,
            "nuevo": self.nuevo,
            "detalle": self.detalle,
            "bloquea": self.bloquea,
        }


@dataclass(frozen=True, slots=True)
class Veredicto:
    estado: str
    hallazgos: tuple[Hallazgo, ...] = ()

    @property
    def se_usa(self) -> bool:
        return self.estado in ACEPTADAS

    @property
    def mensaje(self) -> str | None:
        frases = [h.detalle for h in self.hallazgos if h.bloquea]
        return " ".join(frases) if frases else None


def normalizar_numero(valor: Any) -> Decimal | None:
    """`"0,5 %"`, `"0.50"`, `0.5` -> `Decimal("0.5")`. `None`, `""`, `"s/d"`, `NaN` e infinitos -> `None`.

    Nunca interpreta un dato faltante como 0. Una cadena con cifras y puntos de miles («7.500.000») no es un
    porcentaje: solo se acepta un separador decimal."""
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, Decimal):
        return valor if valor.is_finite() else None
    if isinstance(valor, (int, float)):
        try:
            d = Decimal(str(valor))
        except InvalidOperation:
            return None
        return d if d.is_finite() else None
    texto = str(valor).strip().lower().replace("%", "").strip()
    if texto in _SIN_DATO_TEXTOS:
        return None
    if not _NUMERO.fullmatch(texto):
        return None
    try:
        d = Decimal(texto.replace(",", "."))
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def formatear_pct(valor: Decimal) -> str:
    """`0.5` -> `0,50`; `0.001` -> `0,001`; `3` -> `3,00` (coma decimal, al menos dos decimales)."""
    d = valor.normalize()
    texto = format(d, "f")
    entero, _, decimales = texto.partition(".")
    return f"{entero},{decimales.ljust(2, '0')}"


def formatear_pesos(valor: Decimal) -> str:
    """`1500` -> `$ 1.500`; con centavos `$ 1.500,50`."""
    q = valor.quantize(Decimal("0.01"))
    entero, _, cent = format(q, "f").partition(".")
    miles = f"{int(entero):,}".replace(",", ".")
    return f"$ {miles}" if cent == "00" else f"$ {miles},{cent}"


def _comision(instr: TarifaInstrumento) -> Decimal | None:
    return comision_menor_volumen(instr.tramos, instr.comision_pct)[0]


def _etiqueta(tipo: str) -> str:
    return ETIQUETA_TIPO.get(tipo, tipo)


def _todos_los_pct(t: TarifaBroker) -> list[tuple[str, str, Decimal]]:
    salida: list[tuple[str, str, Decimal]] = []
    for i in t.instrumentos:
        if i.comision_pct is not None:
            salida.append((i.tipo, "comision_pct", i.comision_pct))
        salida.extend((i.tipo, "comision_pct", tr.comision_pct) for tr in i.tramos)
    salida.extend(("derechos", d.clase, d.pct) for d in t.derechos_mercado)
    return salida


def _comparables(t: TarifaBroker) -> dict[tuple[str, str], Decimal | bool]:
    """Las cifras y banderas que se comparan entre lecturas, por `(tipo, campo)`. Un valor ausente no figura."""
    salida: dict[tuple[str, str], Decimal | bool] = {}
    for i in t.instrumentos:
        com = _comision(i)
        if com is not None:
            salida[(i.tipo, "comision_pct")] = com
        if i.minimo_ars is not None:
            salida[(i.tipo, "minimo_ars")] = i.minimo_ars
        if i.incluye_iva is not None:
            salida[(i.tipo, "incluye_iva")] = i.incluye_iva
        if i.incluye_derechos is not None:
            salida[(i.tipo, "incluye_derechos")] = i.incluye_derechos
    for d in t.derechos_mercado:
        salida[("derechos", d.clase)] = d.pct
    return salida


def _frase_valor(campo: str, valor: Decimal | bool) -> str:
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    return formatear_pesos(valor) if campo == "minimo_ars" else f"{formatear_pct(valor)} %"


def _nombre_campo(tipo: str, campo: str) -> str:
    if tipo == "derechos":
        return f"los derechos de mercado de {campo.replace('acciones_ar', 'acciones').replace('cedear', 'CEDEAR')}"
    etiqueta = _etiqueta(tipo)
    return {
        "comision_pct": f"la comisión de {etiqueta}",
        "minimo_ars": f"el mínimo de {etiqueta}",
        "incluye_iva": f"lo que informa sobre IVA en {etiqueta}",
        "incluye_derechos": f"lo que informa sobre derechos en {etiqueta}",
    }.get(campo, f"{campo} de {etiqueta}")


def _rango(nueva: TarifaBroker, nombre: str) -> list[Hallazgo]:
    salida: list[Hallazgo] = []
    for tipo, campo, pct in _todos_los_pct(nueva):
        if pct < 0 or pct > PCT_MAX:
            salida.append(
                Hallazgo(
                    "fuera_de_rango",
                    tipo,
                    campo,
                    None,
                    str(pct),
                    f"{nombre}: {_nombre_campo(tipo, campo)} leída ({formatear_pct(pct)} %) está fuera del rango "
                    f"de 0 a {PCT_MAX} %. No se usa.",
                )
            )
    for i in nueva.instrumentos:
        if i.minimo_ars is not None and i.minimo_ars < 0:
            salida.append(
                Hallazgo(
                    "minimo_negativo",
                    i.tipo,
                    "minimo_ars",
                    None,
                    str(i.minimo_ars),
                    f"{nombre}: el mínimo de {_etiqueta(i.tipo)} leído es negativo. No se usa.",
                )
            )
    return salida


def _escala(nueva: TarifaBroker, nombre: str) -> list[Hallazgo]:
    salida: list[Hallazgo] = []
    for i in nueva.instrumentos:
        if i.tipo == "caucion_colocadora":
            continue
        for com in {c for c in [_comision(i), *[t.comision_pct for t in i.tramos]] if c is not None}:
            if 0 < com < ESCALA_MINIMA_COMISION:
                salida.append(
                    Hallazgo(
                        "escala",
                        i.tipo,
                        "comision_pct",
                        None,
                        str(com),
                        f"{nombre}: la comisión de {_etiqueta(i.tipo)} leída ({formatear_pct(com)} %) es demasiado "
                        "chica para ser un porcentaje: puede ser un error de escala. No la usamos hasta que la "
                        "confirmes.",
                    )
                )
    return salida


def _cambios(nueva: TarifaBroker, aceptada: TarifaBroker, nombre: str) -> list[Hallazgo]:
    antes, ahora = _comparables(aceptada), _comparables(nueva)
    salida: list[Hallazgo] = []
    for clave in sorted(antes):
        tipo, campo = clave
        viejo = antes[clave]
        if clave not in ahora:
            salida.append(
                Hallazgo(
                    "desaparece",
                    tipo,
                    campo,
                    str(viejo),
                    None,
                    f"{nombre} ya no informa {_nombre_campo(tipo, campo)} (antes: {_frase_valor(campo, viejo)}): "
                    "no la usamos hasta que la confirmes.",
                )
            )
            continue
        nuevo = ahora[clave]
        if isinstance(viejo, bool) or isinstance(nuevo, bool):
            if viejo != nuevo:
                salida.append(
                    Hallazgo(
                        "cambio_bandera",
                        tipo,
                        campo,
                        str(viejo),
                        str(nuevo),
                        f"{nombre} cambió {_nombre_campo(tipo, campo)} (antes: {_frase_valor(campo, viejo)}, ahora: "
                        f"{_frase_valor(campo, nuevo)}): no la usamos hasta que la confirmes.",
                    )
                )
            continue
        if viejo == nuevo:
            continue
        grande = viejo == 0 or abs(nuevo - viejo) / viejo > CAMBIO_MAXIMO
        if grande:
            salida.append(
                Hallazgo(
                    "cambio_grande",
                    tipo,
                    campo,
                    str(viejo),
                    str(nuevo),
                    f"{nombre} cambió {_nombre_campo(tipo, campo)} de {_frase_valor(campo, viejo)} a "
                    f"{_frase_valor(campo, nuevo)}: no la usamos hasta que la confirmes.",
                )
            )
    return salida


def validar(
    nueva: TarifaBroker, aceptada: TarifaBroker | None = None, *, nombre_broker: str | None = None
) -> Veredicto:
    """El veredicto de una lectura `ok` contra la última tarifa aceptada (o `None` si es la primera)."""
    nombre = nombre_broker or nueva.broker.upper()
    if nueva.estado != "ok":
        return Veredicto(ERROR if nueva.estado == "error" else SIN_DATO)
    rechazos = _rango(nueva, nombre)
    if rechazos:
        return Veredicto(RECHAZADA, tuple(rechazos))
    escala = _escala(nueva, nombre)
    if escala:
        return Veredicto(RETENIDA_ESCALA, tuple(escala))
    informativos = tuple(
        Hallazgo(
            "comision_cero",
            i.tipo,
            "comision_pct",
            None,
            "0",
            f"{nombre}: sin comisión de tarifario en {_etiqueta(i.tipo)} (puede ser una promoción).",
            bloquea=False,
        )
        for i in nueva.instrumentos
        if _comision(i) == 0
    )
    if aceptada is not None:
        cambios = _cambios(nueva, aceptada, nombre)
        if cambios:
            return Veredicto(RETENIDA_CAMBIO, tuple(cambios) + informativos)
    return Veredicto(VALIDA, informativos)


def hallazgos_desde_json(crudo: list[Mapping[str, Any]]) -> tuple[Hallazgo, ...]:
    return tuple(
        Hallazgo(
            str(h["codigo"]),
            str(h["tipo"]),
            str(h["campo"]),
            h.get("anterior"),
            h.get("nuevo"),
            str(h["detalle"]),
            bool(h.get("bloquea", True)),
        )
        for h in crudo
    )
