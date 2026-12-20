"""Tarifarios de brokers: bajar, validar, guardar y entregar al motor (G25, B2 a B5).

La descarga la hace un adaptador que se inyecta (`leer_fn`): esta capa no sabe de red. Un fallo de un broker no detiene
a los demás ni a la corrida: se guarda la lectura con su motivo y se sigue usando la última tarifa guardada, con su
fecha. Todo se guarda en `tarifas_broker` (append-only, una fila por lectura).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import date
from typing import Any

from inversor.config.carga import config
from inversor.dominio.costos.tarifa_modelos import TarifaBroker
from inversor.dominio.costos.tarifario_motor import (
    BROKER_DE_DERECHOS,
    USADA,
    VENCIDA,
    VIEJA,
    Candidata,
    Vigente,
    antiguedad_dias,
    catalogo_con_derechos_supuestos,
    elegir_vigente,
    filas_para_motor,
    procedencia_texto,
)
from inversor.dominio.costos.tarifas import etiqueta_fecha
from inversor.dominio.costos.validar_tarifas import (
    CONFIRMADA,
    ERROR,
    RETENIDAS,
    SIN_DATO,
    VALIDA,
    Hallazgo,
    hallazgos_desde_json,
    validar,
)
from inversor.nucleo.fechas import hoy_ba

PLAN = "estandar"
LeerTarifa = Callable[[str], TarifaBroker]


def _nombre(catalogo: dict[str, Any], broker: str) -> str:
    return str(((catalogo.get("brokers") or {}).get(broker) or {}).get("nombre") or broker.upper())


def actualizar_tarifas(
    repo: Any,
    leer_fn: LeerTarifa,
    brokers: Sequence[str],
    *,
    catalogo: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Lee, valida y guarda la tarifa de cada broker. Devuelve un resumen por broker; nunca lanza por una fuente."""
    cat = catalogo if catalogo is not None else config("comisiones")
    salida: list[dict[str, Any]] = []
    for broker in brokers:
        nombre = _nombre(cat, broker)
        try:
            tarifa = leer_fn(broker)
        except Exception as exc:  # noqa: BLE001 - una fuente no detiene a las demás
            salida.append(
                {"broker": broker, "nombre": nombre, "lectura": "error", "validacion": ERROR, "mensaje": str(exc)[:300]}
            )
            continue
        aceptada = repo.ultima_tarifa_aceptada(broker, tarifa.plan)
        veredicto = validar(tarifa, aceptada["tarifa"] if aceptada else None, nombre_broker=nombre)
        repo.guardar_lectura_tarifa(tarifa, veredicto.estado, veredicto.hallazgos)
        mensaje = veredicto.mensaje or (tarifa.motivo if tarifa.estado != "ok" else None)
        salida.append(
            {
                "broker": broker,
                "nombre": nombre,
                "lectura": tarifa.estado,
                "validacion": veredicto.estado,
                "mensaje": mensaje,
                "se_usa": veredicto.se_usa,
            }
        )
    return salida


def confirmar_tarifa(repo: Any, broker: str, plan: str = PLAN) -> dict[str, Any] | None:
    """La persona confirma una lectura retenida: se agrega una fila `confirmada` (no se edita la anterior)."""
    pendiente = repo.tarifa_retenida_pendiente(broker, plan)
    if pendiente is None:
        return None
    nueva_id = repo.guardar_lectura_tarifa(pendiente["tarifa"], CONFIRMADA, (), confirma_a=int(pendiente["id"]))
    repo.registrar_auditoria("tarifa.confirmada", f"{broker}/{plan}", {"lectura": pendiente["id"], "fila": nueva_id})
    return {"id": nueva_id, "confirma_a": pendiente["id"]}


def _vigente(repo: Any, broker: str, hoy: date, plan: str = PLAN) -> Vigente:
    filas = repo.listar_tarifas_aceptadas(broker, plan)
    return elegir_vigente([Candidata(int(f["id"]), f["tarifa"]) for f in filas], hoy)


def _instrumento_api(instr: Any) -> dict[str, Any]:
    d: dict[str, Any] = instr.model_dump(mode="json")
    d["clases_costo"] = list(instr.clases_costo)
    return d


def estado_tarifarios(
    repo: Any,
    *,
    hoy: date | None = None,
    catalogo: dict[str, Any] | None = None,
    motivo_no_legible: Callable[[str], str | None] = lambda _b: None,
    ids_legibles: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Estado por broker del catálogo (en el orden del catálogo): qué tarifa se usa, de cuándo, y qué avisos hay."""
    dia = hoy or hoy_ba()
    cat = catalogo if catalogo is not None else config("comisiones")
    brokers: list[dict[str, Any]] = []
    for broker in cat.get("brokers") or {}:
        nombre = _nombre(cat, broker)
        motivo_nl = motivo_no_legible(broker)
        legible = motivo_nl is None if ids_legibles is None else broker in ids_legibles
        vig = _vigente(repo, broker, dia)
        ultima = repo.ultima_lectura_tarifa(broker, PLAN)
        retenida = repo.tarifa_retenida_pendiente(broker, PLAN)
        avisos: list[str] = []
        tarifa_api: dict[str, Any] | None = None
        if vig.tarifa is not None:
            t = vig.tarifa
            tarifa_api = {
                "fecha_lectura": t.fecha_lectura.isoformat(),
                "descargado_en": t.descargado_en,
                "antiguedad_dias": vig.dias,
                "vigente_desde": t.vigente_desde.isoformat() if t.vigente_desde else None,
                "orientativo": t.orientativo,
                "url": t.url,
                "hash_fragmento": t.hash_fragmento,
                "procedencia": procedencia_texto(nombre, t.fecha_lectura, dia),
                "instrumentos": [_instrumento_api(i) for i in t.instrumentos],
                "derechos_mercado": [d.model_dump(mode="json") for d in t.derechos_mercado],
            }
            if t.orientativo:
                avisos.append(f"{nombre} publica estos valores como orientativos: el costo es una estimación.")
            if vig.estado == VIEJA:
                avisos.append(f"La tarifa de {nombre} es de hace {vig.dias} días: puede haber cambiado.")
        if vig.estado == VENCIDA:
            avisos.append(f"{nombre}: {vig.motivo}.")
        if vig.vigencia_futura:
            avisos.append(
                f"{nombre} publicó una tarifa que rige desde el {etiqueta_fecha(vig.vigencia_futura.isoformat())}: "
                "hasta entonces se usa la anterior."
            )
        retenida_api = None
        if retenida is not None:
            hallazgos = hallazgos_desde_json(retenida["hallazgos"])
            mensaje = " ".join(h.detalle for h in hallazgos if h.bloquea)
            retenida_api = {
                "id": retenida["id"],
                "fecha_lectura": retenida["fecha_lectura"],
                "validacion": retenida["validacion"],
                "mensaje": mensaje,
                "hallazgos": [h.a_dict() for h in hallazgos],
                "confirmable": retenida["validacion"] in RETENIDAS,
            }
            avisos.append(mensaje)
        elif ultima is not None and ultima["validacion"] == "rechazada":
            avisos.append(" ".join(h.detalle for h in hallazgos_desde_json(ultima["hallazgos"]) if h.bloquea))
        if ultima is not None and ultima["estado_extraccion"] != "ok":
            donde = (
                f"se usa la del {etiqueta_fecha(vig.tarifa.fecha_lectura.isoformat())}"
                if vig.tarifa
                else "no hay ninguna guardada"
            )
            avisos.append(f"La última lectura de {nombre} falló ({ultima['motivo']}); {donde}.")
        estado = "no_legible" if not legible else vig.estado
        brokers.append(
            {
                "broker": broker,
                "nombre": nombre,
                "legible": legible,
                "motivo_no_legible": motivo_nl,
                "estado": estado,
                "motivo": vig.motivo if estado in (VENCIDA, "sin_lectura") else None,
                "tarifa": tarifa_api,
                "ultima_lectura": (
                    {
                        "fecha_lectura": ultima["fecha_lectura"],
                        "descargado_en": ultima["descargado_en"],
                        "estado": ultima["estado_extraccion"],
                        "validacion": ultima["validacion"],
                        "motivo": ultima["motivo"],
                    }
                    if ultima
                    else None
                ),
                "retenida": retenida_api,
                "avisos": [a for a in avisos if a],
            }
        )
    return {"hoy": dia.isoformat(), "brokers": brokers}


def tarifario_para_contexto(
    repo: Any, *, hoy: date | None = None, catalogo: dict[str, Any] | None = None
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any]]:
    """Para `ctx.comisiones`: filas del motor de la última tarifa válida y usada de cada broker, un resumen por broker
    con su procedencia y avisos, y el catálogo con los derechos de mercado de IOL como supuesto declarado (OG-5)."""
    dia = hoy or hoy_ba()
    cat = catalogo if catalogo is not None else config("comisiones")
    filas: list[dict[str, Any]] = []
    resumen: dict[str, dict[str, Any]] = {}
    derechos_de: TarifaBroker | None = None
    estados = {b["broker"]: b for b in estado_tarifarios(repo, hoy=dia, catalogo=cat)["brokers"]}
    for broker in cat.get("brokers") or {}:
        vig = _vigente(repo, broker, dia)
        e = estados[broker]
        if vig.tarifa is not None:
            filas.extend(filas_para_motor(vig.tarifa))
            if broker == BROKER_DE_DERECHOS:
                derechos_de = vig.tarifa
        if vig.tarifa is None and not e["avisos"] and e["estado"] in ("sin_lectura", "no_legible"):
            continue
        t = e["tarifa"]
        resumen[broker] = {
            "estado": e["estado"],
            "fecha_lectura": t["fecha_lectura"] if t else None,
            "antiguedad_dias": t["antiguedad_dias"] if t else None,
            "vigente_desde": t["vigente_desde"] if t else None,
            "orientativo": bool(t and t["orientativo"]),
            "procedencia": t["procedencia"] if t else None,
            "retenida": e["retenida"] is not None,
            "avisos": e["avisos"],
        }
    catalogo_salida = catalogo_con_derechos_supuestos(cat, derechos_de, _nombre(cat, BROKER_DE_DERECHOS))
    return filas, resumen, catalogo_salida


def resumen_para_informe(resultados: Sequence[dict[str, Any]], estado: dict[str, Any]) -> list[str]:
    """Avisos del informe: qué pasó con cada tarifa en esta corrida y de qué fecha son los costos."""
    avisos: list[str] = []
    for r in resultados:
        if r["lectura"] != "ok" or not r.get("se_usa", False):
            if r.get("mensaje"):
                avisos.append(f"Tarifas de brokers: {r['mensaje']}")
    for b in estado["brokers"]:
        t = b["tarifa"]
        if t and t["antiguedad_dias"]:
            avisos.append(f"Costos de {b['nombre']} al {etiqueta_fecha(t['fecha_lectura'])}.")
    return avisos


__all__ = [
    "USADA",
    "Hallazgo",
    "SIN_DATO",
    "VALIDA",
    "actualizar_tarifas",
    "antiguedad_dias",
    "confirmar_tarifa",
    "estado_tarifarios",
    "resumen_para_informe",
    "tarifario_para_contexto",
]
