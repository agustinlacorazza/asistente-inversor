"""De las lecturas guardadas a lo que usa el motor de costos (G25, B5). Puro, sin E/S.

- `elegir_vigente`: de las lecturas aceptadas (la más nueva primero), cuál se usa hoy: la última con vigencia que ya
  empezó y con menos de 180 días. Una lectura retenida, rechazada o con error nunca llega acá.
- `filas_para_motor`: la tarifa como filas `{broker, plan, clase, campo, valor, fecha}`, que es lo que entra a
  `ctx.comisiones.tarifario` y a `dominio/costos/tarifas.py` (precedencia por campo: propias > tarifario > catálogo).
- `catalogo_con_derechos_supuestos`: los derechos de mercado que publica IOL entran al catálogo como **supuesto
  declarado** (no pudimos leer la cifra en BYMA) y solo donde `comisiones.json` no tiene una cifra propia (OG-5).
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from inversor.dominio.costos.tarifa_modelos import CLASES_DERECHOS, TarifaBroker, comision_menor_volumen
from inversor.dominio.costos.tarifas import CAMPO_TRAMOS, etiqueta_fecha
from inversor.dominio.costos.validar_tarifas import DIAS_TARIFA_VENCIDA, DIAS_TARIFA_VIEJA

FUENTE_DERECHOS_SUPUESTO = "tarifario_derechos_supuesto"
BROKER_DE_DERECHOS = "iol"

USADA = "usada"
VIEJA = "vieja"
VENCIDA = "vencida"
SIN_LECTURA = "sin_lectura"


@dataclass(frozen=True, slots=True)
class Candidata:
    """Una lectura aceptada guardada: su número de fila y la tarifa."""

    id: int
    tarifa: TarifaBroker


@dataclass(frozen=True, slots=True)
class Vigente:
    """Qué tarifa se usa hoy para un broker y por qué. `tarifa` es `None` cuando no se usa ninguna."""

    estado: str
    tarifa: TarifaBroker | None = None
    fila_id: int | None = None
    dias: int | None = None
    motivo: str | None = None
    vigencia_futura: date | None = None


def antiguedad_dias(fecha_lectura: date, hoy: date) -> int:
    """Días calendario (hora de Buenos Aires) desde la última lectura exitosa; nunca negativa."""
    return max(0, (hoy - fecha_lectura).days)


def elegir_vigente(candidatas: Sequence[Candidata], hoy: date) -> Vigente:
    """La tarifa que se usa hoy. `candidatas` viene de la más nueva a la más vieja y ya filtrada a las aceptadas."""
    futura: date | None = None
    for c in candidatas:
        desde = c.tarifa.vigente_desde
        if desde is not None and desde > hoy:
            futura = desde if futura is None else min(futura, desde)
            continue
        dias = antiguedad_dias(c.tarifa.fecha_lectura, hoy)
        if dias > DIAS_TARIFA_VENCIDA:
            meses = dias // 30
            return Vigente(
                VENCIDA,
                None,
                c.id,
                dias,
                f"tarifa de hace {meses} meses, volvé a bajarla",
                futura,
            )
        return Vigente(VIEJA if dias > DIAS_TARIFA_VIEJA else USADA, c.tarifa, c.id, dias, None, futura)
    motivo = (
        f"la tarifa nueva rige desde el {etiqueta_fecha(futura.isoformat())}; hasta entonces no hay otra guardada"
        if futura
        else "todavía no se bajó ninguna tarifa"
    )
    return Vigente(SIN_LECTURA, None, None, None, motivo, futura)


def procedencia_texto(nombre_broker: str, fecha_lectura: date, hoy: date) -> str:
    """«tarifario de IOL, hoy», «… al 16/12/2026» o «… (hace 35 días: puede haber cambiado)»."""
    dias = antiguedad_dias(fecha_lectura, hoy)
    if dias == 0:
        return f"tarifario de {nombre_broker}, hoy"
    al = f"tarifario de {nombre_broker} al {etiqueta_fecha(fecha_lectura.isoformat())}"
    return f"{al} (hace {dias} días: puede haber cambiado)" if dias > DIAS_TARIFA_VIEJA else al


def _fila(broker: str, plan: str, clase: str, campo: str, valor: Any, fecha: str) -> dict[str, Any]:
    return {"broker": broker, "plan": plan, "clase": clase, "campo": campo, "valor": valor, "fecha": fecha}


def filas_para_motor(tarifa: TarifaBroker) -> list[dict[str, Any]]:
    """La tarifa como filas del motor, una por clase de costo y campo; lo que no se pudo leer no genera fila.

    Los porcentajes y montos viajan como texto decimal (`"0.5"`), las banderas como booleanos y los tramos como lista
    `[{"desde", "comision_pct"}]` (el motor toma el de menor `desde`)."""
    if tarifa.estado != "ok":
        return []
    fecha = tarifa.fecha_lectura.isoformat()
    filas: list[dict[str, Any]] = []
    for instr in tarifa.instrumentos:
        pct, _ = comision_menor_volumen(instr.tramos, instr.comision_pct)
        for clase in instr.clases_costo:
            if instr.tipo == "caucion_colocadora":
                if pct is not None and instr.periodicidad == "anual":
                    filas.append(_fila(tarifa.broker, tarifa.plan, clase, "comision_pct_anual", str(pct), fecha))
                continue
            if pct is not None:
                con_desde = [t for t in instr.tramos if t.desde is not None]
                if len(instr.tramos) >= 2 and con_desde:
                    valor: Any = [{"desde": str(t.desde), "comision_pct": str(t.comision_pct)} for t in con_desde]
                    filas.append(_fila(tarifa.broker, tarifa.plan, clase, CAMPO_TRAMOS, valor, fecha))
                else:
                    filas.append(_fila(tarifa.broker, tarifa.plan, clase, "comision_pct", str(pct), fecha))
            if instr.minimo_ars is not None:
                filas.append(_fila(tarifa.broker, tarifa.plan, clase, "minimo_ars", str(instr.minimo_ars), fecha))
            if instr.incluye_iva is not None:
                filas.append(_fila(tarifa.broker, tarifa.plan, clase, "incluye_iva", instr.incluye_iva, fecha))
            if instr.incluye_derechos is not None:
                filas.append(
                    _fila(tarifa.broker, tarifa.plan, clase, "incluye_derechos", instr.incluye_derechos, fecha)
                )
    return filas


def catalogo_con_derechos_supuestos(
    catalogo: Mapping[str, Any], tarifa: TarifaBroker | None, nombre_broker: str = "IOL"
) -> dict[str, Any]:
    """Copia del catálogo con los derechos de mercado de `tarifa` donde `comisiones.json` no tiene cifra (OG-5).

    Cada derecho entra con `supuesto: true` y la fuente «Tarifario de IOL al dd/mm/aaaa (no pudimos leer la cifra en
    BYMA; supuesto declarado)». Si el catálogo ya trae una cifra, esa manda. El IVA sobre derechos entra solo si
    todos los derechos leídos dicen lo mismo. Sin tarifa o sin derechos, el catálogo queda igual."""
    salida = copy.deepcopy(dict(catalogo))
    if tarifa is None or tarifa.estado != "ok" or not tarifa.derechos_mercado:
        return salida
    mercado = salida.setdefault("mercado", {})
    derechos = mercado.setdefault("derechos", {})
    usados = 0
    for d in tarifa.derechos_mercado:
        if d.clase not in CLASES_DERECHOS:
            continue
        actual = derechos.setdefault(d.clase, {})
        if actual.get("pct") is not None:
            continue
        derechos[d.clase] = {**actual, "pct": str(d.pct), "fuente": FUENTE_DERECHOS_SUPUESTO, "supuesto": True}
        usados += 1
    iva_sobre = {d.mas_iva for d in tarifa.derechos_mercado}
    actual_iva = mercado.get("iva_sobre_derechos") or {}
    if actual_iva.get("valor") is None and len(iva_sobre) == 1 and None not in iva_sobre:
        mercado["iva_sobre_derechos"] = {
            **actual_iva,
            "valor": next(iter(iva_sobre)),
            "fuente": FUENTE_DERECHOS_SUPUESTO,
            "supuesto": True,
        }
        usados += 1
    if usados:
        al = etiqueta_fecha(tarifa.fecha_lectura.isoformat())
        salida.setdefault("fuentes", {})[FUENTE_DERECHOS_SUPUESTO] = {
            "titulo": f"Tarifario de {nombre_broker} al {al} (no pudimos leer la cifra en BYMA; supuesto declarado)",
            "url": tarifa.url,
            "consultado": tarifa.fecha_lectura.isoformat(),
            "vigente_desde": tarifa.vigente_desde.isoformat() if tarifa.vigente_desde else None,
            "respaldo": (
                f"Derechos de mercado según {nombre_broker}, asumidos iguales para todos los brokers: no pudimos "
                "leer la cifra en BYMA."
            ),
        }
    return salida
