"""Costo del mismo aporte en cada broker elegido y cuál conviene (B6, G24). Puro, sin E/S.

Reglas (casos del Economista, `g24_casos_economista.md` §2):

- Todos los brokers se miden sobre **la misma lista de compras** (la armada sin costos de broker), nunca una por broker.
- El costo comparado es siempre el total: comisión + derechos + IVA, como lo publique cada broker.
- Basta una línea sin tarifa para que **todo** el broker sea «s/d»: un costo parcial subestima y nunca se compara.
- Gana el de menor total entre los que tienen dato; un «s/d» no gana. Empate: el principal del perfil si está entre
  los empatados y, si no, el primero del catálogo (no depende del orden en que se tildaron los brokers).
- «Todos» (lista vacía) equivale a la lista completa del catálogo.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

from inversor.dominio.costos.calculo import costo_operacion
from inversor.dominio.costos.tarifas import ORIGEN_CATALOGO, ORIGEN_MIXTA, ORIGEN_PROPIA, ORIGEN_TARIFARIO

LIQUIDEZ = "LIQUIDEZ"
TODOS = "todos"

# Cómo se redacta el resultado (la pantalla elige el texto con esto; los textos son de la interfaz).
MODO_NINGUNO = "ninguno"  # ningún broker elegido tiene tarifa
MODO_SIN_OPERACIONES = "sin_operaciones"  # el reparto no tiene nada para costear (100 % liquidez)
MODO_UNICO = "unico"  # un solo broker elegido: «Costo en X», sin comparar
MODO_CONVIENE = "conviene"  # al menos dos brokers con dato: «Conviene operar en X»
MODO_ENTRE_LOS_QUE_TIENEN = "entre_los_que_tienen_tarifa"  # solo uno de varios tiene dato: no se afirma «conviene»

_CIEN = Decimal("100")
_CENTAVO = Decimal("0.01")
_CERO = Decimal("0.00")

_ORIGEN_POR_METODO = {
    "comision_propia": ORIGEN_PROPIA,
    "tarifario": ORIGEN_TARIFARIO,
    "tarifario_tramo": ORIGEN_TARIFARIO,
}


@dataclass(frozen=True, slots=True)
class Seleccion:
    """Los brokers a comparar, normalizados: sin repetidos, ids conocidos y en el orden del catálogo."""

    ids: tuple[str, ...]
    todos: bool
    ignorados: tuple[str, ...] = ()
    sin_reconocidos: bool = False  # se pidieron ids pero ninguno existe: se usó «todos» y la pantalla lo avisa


def _q(valor: Decimal) -> Decimal:
    return valor.quantize(_CENTAVO, rounding=ROUND_HALF_EVEN)


def ids_del_catalogo(catalogo: Mapping[str, Any] | None) -> tuple[str, ...]:
    return tuple((catalogo or {}).get("brokers") or ())


def normalizar_seleccion(pedido: Sequence[str] | str | None, ids_catalogo: Sequence[str]) -> Seleccion:
    """`[]`, `None`, `"todos"` o la lista completa, en cualquier orden, dan lo mismo (y la misma huella).

    Un id que el catálogo no tiene se ignora; si no queda ninguno, equivale a «todos» y se marca `sin_reconocidos`."""
    catalogo = tuple(dict.fromkeys(ids_catalogo))
    if pedido is None or isinstance(pedido, str):
        lista: list[str] = [] if pedido is None else [pedido]
    else:
        lista = [str(x) for x in pedido]
    if not lista or TODOS in lista:
        return Seleccion(catalogo, True)
    conocidos = set(catalogo)
    ignorados = tuple(dict.fromkeys(x for x in lista if x not in conocidos))
    elegidos = {x for x in lista if x in conocidos}
    if not elegidos:
        return Seleccion(catalogo, True, ignorados, sin_reconocidos=True)
    ordenados = tuple(b for b in catalogo if b in elegidos)
    return Seleccion(ordenados, ordenados == catalogo, ignorados)


def _origen_de(metodo: str) -> str:
    return _ORIGEN_POR_METODO.get(metodo, ORIGEN_CATALOGO)


def _texto_procedencia(origen: str | None, nombre: str, fecha: date | None) -> str | None:
    if origen is None:
        return None
    if origen == ORIGEN_PROPIA:
        return f"Cargada por vos el {fecha.isoformat()}" if fecha else "Cargada por vos"
    if origen == ORIGEN_TARIFARIO:
        return f"Tarifario de {nombre} al {fecha.strftime('%d/%m/%Y')}" if fecha else f"Tarifario de {nombre}"
    if origen == ORIGEN_CATALOGO:
        return f"Catálogo de comisiones de {nombre}"
    return f"Varias fuentes ({nombre})"


def _linea(desglose: Any, ticker: str) -> dict[str, Any]:
    return {
        "ticker": ticker,
        "lado": desglose.lado,
        "clase": desglose.clase,
        "monto": f"{abs(desglose.monto_ars):.2f}",
        "comision": f"{desglose.comision.valor_ars:.2f}",
        "derechos": f"{desglose.derechos.valor_ars:.2f}",
        "iva": f"{desglose.iva.valor_ars:.2f}",
        "total": f"{desglose.total_ars:.2f}",
        "minimo_actuo": desglose.minimo_actuo,
        "incierto": desglose.incierto,
    }


def costo_de_broker(
    items: Sequence[Mapping[str, Any]],
    clase_costo_de_tk: Mapping[str, str],
    aporte: Decimal,
    broker: str,
    plan: str,
    catalogo: Mapping[str, Any],
    *,
    comisiones_propias: Sequence[Mapping[str, Any]] = (),
    tarifario: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Costo total de `items` (la lista de compras) en un broker, con procedencia, fecha e incertidumbre."""
    nombre = str(((catalogo.get("brokers") or {}).get(broker) or {}).get("nombre") or broker)
    lineas: list[dict[str, Any]] = []
    total = _CERO
    solo_comisiones = _CERO
    incierto = False
    motivo: str | None = None
    origenes: list[str] = []
    fechas: list[date] = []
    avisos: list[str] = []
    for it in items:
        tk = str(it["ticker"])
        monto = abs(Decimal(str(it["monto"])))
        if tk == LIQUIDEZ or monto <= 0:
            continue
        d = costo_operacion(
            monto,
            broker,
            plan,
            clase_costo_de_tk.get(tk, "cedear"),
            str(it.get("lado") or "compra"),
            dict(catalogo),
            comisiones_propias=list(comisiones_propias),
            tarifario=list(tarifario),
        )
        if d.total_ars is None:
            motivo = motivo or d.motivo_sd or f"{broker}: sin tarifa."
            continue
        lineas.append(_linea(d, tk))
        total += d.total_ars
        solo_comisiones += d.comision.valor_ars or _CERO
        incierto = incierto or d.incierto
        origenes.append(_origen_de(d.comision.procedencia.metodo))
        if d.comision.procedencia.fecha_dato is not None:
            fechas.append(d.comision.procedencia.fecha_dato)
        avisos.extend(a for a in d.avisos if a not in avisos)

    base: dict[str, Any] = {"broker": broker, "nombre": nombre, "plan": plan}
    if motivo is not None:
        return {
            **base,
            "total_ars": None,
            "pct_aporte": None,
            "incierto": False,
            "motivo_sd": motivo,
            "procedencia": None,
            "fecha_tarifa": None,
            "procedencia_texto": None,
            "solo_comisiones_ars": None,
            "lineas": [],
            "avisos": [],
        }
    distintos = set(origenes)
    procedencia = None if not distintos else (next(iter(distintos)) if len(distintos) == 1 else ORIGEN_MIXTA)
    fecha = min(fechas) if fechas else None  # la más vieja: es la que manda sobre cuánto confiar en la tarifa
    total = _q(total)
    pct = _q(total / aporte * _CIEN) if aporte > 0 else None
    return {
        **base,
        "total_ars": f"{total:.2f}",
        "pct_aporte": f"{pct:.2f}" if pct is not None else None,
        "incierto": incierto,
        "motivo_sd": None,
        "procedencia": procedencia,
        "fecha_tarifa": fecha.isoformat() if fecha else None,
        "procedencia_texto": _texto_procedencia(procedencia, nombre, fecha),
        "solo_comisiones_ars": f"{_q(solo_comisiones):.2f}",
        "lineas": lineas,
        "avisos": avisos,
    }


def inciertos_que_podrian_ganar(con_dato: Sequence[Mapping[str, Any]], elegido: str | None) -> list[dict[str, str]]:
    """N1 (fuera del resultado de `comparar_brokers`, para no cambiar el contrato con el motor TS): brokers
    inciertos que no ganaron y cuyo costo optimista (solo comisiones) es menor que el total del elegido:
    si resultara que incluyen el IVA o los derechos, podrían costar menos. Es un aviso, no cambia al elegido."""
    if elegido is None:
        return []
    total_elegido = next((Decimal(c["total_ars"]) for c in con_dato if c["broker"] == elegido), None)
    if total_elegido is None:
        return []
    return [
        {"broker": c["broker"], "nombre": c["nombre"], "solo_comisiones_ars": c["solo_comisiones_ars"]}
        for c in con_dato
        if c["broker"] != elegido
        and c["incierto"]
        and c["solo_comisiones_ars"] is not None
        and Decimal(c["solo_comisiones_ars"]) < total_elegido
    ]


def _clave_orden(c: Mapping[str, Any], principal: str | None, orden_catalogo: Mapping[str, int]) -> tuple:
    total = c["total_ars"]
    return (
        total is None,
        Decimal(total) if total is not None else _CERO,
        0 if c["broker"] == principal else 1,
        orden_catalogo.get(c["broker"], len(orden_catalogo)),
        c["broker"],
    )


def _contra_principal(
    ordenados: Sequence[Mapping[str, Any]], elegido: str | None, principal: str | None, aporte: Decimal
) -> dict[str, Any]:
    """Cuánto más (o menos) cuesta el broker principal contra el elegido; nunca se inventa si falta un dato."""
    vacio: dict[str, Any] = {
        "principal": principal,
        "estado": "no_aplica",
        "diferencia_ars": None,
        "diferencia_pp": None,
    }
    if not principal:
        return vacio
    fila = next((c for c in ordenados if c["broker"] == principal), None)
    if fila is None:
        return {**vacio, "estado": "no_elegido"}
    if fila["total_ars"] is None:
        return {**vacio, "estado": "sin_dato"}
    if elegido is None:
        return vacio
    if elegido == principal:
        return {**vacio, "estado": "es_el_elegido", "diferencia_ars": "0.00", "diferencia_pp": "0.00"}
    mejor = next(c for c in ordenados if c["broker"] == elegido)
    dif = Decimal(fila["total_ars"]) - Decimal(mejor["total_ars"])
    pp = _q(dif / aporte * _CIEN) if aporte > 0 else None
    if dif == 0:  # empató con el elegido (el principal habría ganado el desempate): no hay diferencia que mostrar
        return {**vacio, "estado": "mismo_costo", "diferencia_ars": "0.00", "diferencia_pp": "0.00"}
    return {
        **vacio,
        "estado": "mas_caro",
        "diferencia_ars": f"{_q(dif):.2f}",
        "diferencia_pp": f"{pp:.2f}" if pp is not None else None,
    }


def comparar_brokers(
    items: Sequence[Mapping[str, Any]],
    clase_costo_de_tk: Mapping[str, str],
    aporte: Decimal | float | int | str,
    seleccion: Seleccion,
    *,
    principal: str | None,
    planes: Mapping[str, str],
    plan_defecto: str = "estandar",
    catalogo: Mapping[str, Any] | None,
    comisiones_propias: Sequence[Mapping[str, Any]] = (),
    tarifario: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Costo de la lista `items` en cada broker de `seleccion`, el que conviene y cómo contarlo.

    `items` es la lista de compras base (sin costos de broker); `clase_costo_de_tk` mapea ticker a clase de costo
    (`cedear`, `bonos`, `letras`, ...)."""
    aporte_dec = max(_CERO, Decimal(str(aporte)))
    cat = catalogo or {}
    orden_catalogo = {b: i for i, b in enumerate(ids_del_catalogo(cat))}
    hay_operaciones = any(str(it["ticker"]) != LIQUIDEZ and abs(Decimal(str(it["monto"]))) > 0 for it in items)
    filas = [
        costo_de_broker(
            items,
            clase_costo_de_tk,
            aporte_dec,
            b,
            str(planes.get(b) or plan_defecto),
            cat,
            comisiones_propias=comisiones_propias,
            tarifario=tarifario,
        )
        for b in seleccion.ids
    ]
    filas.sort(key=lambda c: _clave_orden(c, principal, orden_catalogo))
    con_dato = [c for c in filas if c["total_ars"] is not None]
    sin_dato = [c["broker"] for c in filas if c["total_ars"] is None]

    elegido: str | None = None
    empatados: list[str] = []
    incierto = False
    if con_dato and hay_operaciones:
        elegido = con_dato[0]["broker"]
        minimo = Decimal(con_dato[0]["total_ars"])
        empatados = [c["broker"] for c in con_dato if Decimal(c["total_ars"]) == minimo]
        incierto = bool(con_dato[0]["incierto"])

    if not hay_operaciones:
        modo = MODO_SIN_OPERACIONES
    elif not con_dato:
        modo = MODO_NINGUNO
    elif len(seleccion.ids) == 1:
        modo = MODO_UNICO
    elif len(con_dato) == 1:  # no hay con qué comparar: no se afirma «conviene» (OG-4 c, caso C-6)
        modo = MODO_ENTRE_LOS_QUE_TIENEN
    else:  # al menos dos con dato: hay una comparación real; los «s/d» se listan aparte (caso C-1)
        modo = MODO_CONVIENE

    return {
        "brokers": list(seleccion.ids),
        "todos": seleccion.todos,
        "ignorados": list(seleccion.ignorados),
        "sin_reconocidos": seleccion.sin_reconocidos,
        "costos_por_broker": filas,
        "broker_elegido": elegido,
        "elegido_incierto": incierto,
        "empatados": empatados,
        "sin_dato": sin_dato,
        "modo": modo,
        "contra_principal": _contra_principal(filas, elegido, principal, aporte_dec),
        "incluye_caucion": False,  # OG-6: el costo de la caución del reparto no entra en el total
    }
