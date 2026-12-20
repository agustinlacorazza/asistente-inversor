"""Verificación autoritativa en Python antes de aprobar una decisión (`v4` §5.4)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from inversor.dominio.cartera.asignacion import LIQUIDEZ, construir_detallado
from inversor.dominio.cartera.compras_multibroker import compras_multibroker
from inversor.dominio.cartera.decision_plazo import filas_desde_plan
from inversor.dominio.costos.comparar_brokers import inciertos_que_podrian_ganar
from inversor.dominio.planes.calculo import evaluar
from inversor.dominio.planes.decision import clave_valida, controles_de_riesgo, entrada_sin_plan
from inversor.dominio.planes.ganancia import evaluar_contra_inflacion, ganancia_esperada, pesos_de_compra
from inversor.dominio.planes.planificador import cumple
from inversor.dominio.riesgo.escenarios import CLASES as CLASES_RIESGO

_TOLERANCIA_MONTO = Decimal("0.01")
_TOLERANCIA_PESO = 0.01
_TOLERANCIA_PESOS_GANANCIA = 1  # entre Python y TypeScript la ganancia puede diferir en 1 peso (punto flotante)
_AUSENTE = object()


def brokers_de(entrada: dict[str, Any]) -> list[str]:
    """Los brokers a comparar: `brokers` (lista vacía o ausente = todos). El `broker` suelto de antes sigue valiendo."""
    crudo = entrada.get("brokers")
    if crudo is None and entrada.get("broker"):
        crudo = [entrada["broker"]]
    if isinstance(crudo, str):
        crudo = [crudo]
    return [str(b) for b in (crudo or ())]


class HorizonteInvalido(ValueError):
    """El plazo pedido no es una de las cinco claves reales (largo, moderado_3, moderado_6, alto_3, alto_6)."""


def horizonte_de(entrada: dict[str, Any]) -> str:
    """La clave del plan con la que se decide; la aprobación recalcula con exactamente esa (nunca con otra)."""
    horizonte = str(entrada.get("horizonte") or (entrada.get("objetivo") or {}).get("plan") or "largo")
    if not clave_valida(horizonte):
        raise HorizonteInvalido(f"El plazo '{horizonte}' no existe: largo, moderado_3, moderado_6, alto_3 o alto_6.")
    return horizonte


def _pesos_por_clase(filas: Sequence[dict[str, Any]]) -> list[float]:
    mapa: dict[str, float] = {}
    for f in filas:
        clase = "liquidez" if f["ticker"] == LIQUIDEZ else str(f["clase"])
        mapa[clase] = mapa.get(clase, 0.0) + float(f["peso"])
    return [round(mapa.get(c, 0.0), 2) for c in CLASES_RIESGO]


def _ajustes_desde_propuestas(
    propuestas_filas: Sequence[dict[str, Any]],
    ids_aplicadas: Sequence[int],
    ajustes_manuales: Sequence[dict[str, Any]] = (),
) -> list[dict[str, Any]]:
    aplicadas_set = {int(x) for x in ids_aplicadas}
    grupos: list[list[dict[str, Any]]] = []
    por_grupo: dict[str, int] = {}
    for f in propuestas_filas:
        g = str(f.get("grupo") or "").strip()
        clave = f"{f.get('origen', 'analisis')}:{f.get('consulta_id') or ''}:{g}" if g else ""
        if clave and clave in por_grupo:
            grupos[por_grupo[clave]].append(f)
        else:
            if clave:
                por_grupo[clave] = len(grupos)
            grupos.append([f])

    ajustes: list[dict[str, Any]] = []
    for bloque in grupos:
        prim = bloque[0]
        if int(prim["id"]) not in aplicadas_set:
            continue
        for item in bloque:
            ajustes.append(
                {
                    "objetivo": str(item["objetivo"]),
                    "delta_pp": float(item["aplicable_pp"]),
                    "motivo": str(item.get("motivo") or ""),
                    "grupo": str(item.get("grupo") or ""),
                }
            )
    for aj in ajustes_manuales:
        ajustes.append(
            {
                "objetivo": str(aj["objetivo"]),
                "delta_pp": float(aj["delta_pp"]),
                "motivo": str(aj.get("motivo") or "Ajuste manual"),
                "grupo": str(aj.get("grupo") or ""),
            }
        )
    return ajustes


def evaluar_y_comparar_aprobacion(
    ctx: dict[str, Any],
    propuestas_filas: Sequence[dict[str, Any]],
    entrada: dict[str, Any],
    resultado_cliente: dict[str, Any],
) -> tuple[bool, dict[str, Any]]:
    """Recalcula todo en Python y verifica paridad contra `resultado_cliente`."""
    perfil = ctx["perfil"]
    ajustes_directos = entrada.get("ajustes")
    if isinstance(ajustes_directos, list):
        ajustes = [
            {
                "objetivo": str(a["objetivo"]),
                "delta_pp": float(a["delta_pp"]),
                "motivo": str(a.get("motivo") or ""),
                "grupo": str(a.get("grupo") or ""),
            }
            for a in ajustes_directos
        ]
    else:
        ids_ap = list(entrada.get("propuestas_aplicadas") or entrada.get("propuestasAplicadas") or ())
        ajustes = _ajustes_desde_propuestas(propuestas_filas, ids_ap)

    horizonte = horizonte_de(entrada)
    plan_ctx = (ctx.get("planes") or {}).get(horizonte)
    if horizonte == "largo":
        filas, recortes, recortes_detalle = construir_detallado(
            perfil,
            ctx["bonos_disponibles"],
            ctx["letras_disponibles"],
            tendencias=ctx.get("tendencias"),
            ajustes=ajustes,
        )
    else:
        # Las claves de plazo compran el reparto del plan de su plazo; sin plan: liquidez, nunca la estrategia (H7).
        plan_ctx = plan_ctx or entrada_sin_plan(horizonte)
        filas, recortes, recortes_detalle = filas_desde_plan({**plan_ctx, "clave": horizonte}, perfil, ajustes)
    plan_ctx = plan_ctx or {}
    weights = _pesos_por_clase(filas)

    infracciones = cumple(weights, plan_ctx["limites"]) if plan_ctx.get("limites") else []
    riesgo = evaluar(plan_ctx["escenarios"], weights, 0.95) if plan_ctx.get("escenarios") else None
    if riesgo is not None:  # la IA no puede dejar el reparto bajo el piso ni sobre el riesgo aceptado sin que se vea
        infracciones = [*infracciones, *controles_de_riesgo(plan_ctx, riesgo["esperado"], riesgo["cvar"])]

    aporte_raw = str(entrada.get("aporte_ars") or entrada.get("aporteArs") or entrada.get("aporte") or "0")
    modo = str(entrada.get("modo") or "aislado")
    comisiones = ctx.get("comisiones") or {}
    planes_broker = dict(comisiones.get("planes") or {})
    plan_broker = str(entrada.get("plan_broker") or entrada.get("planBroker") or "estandar")
    tenencias = entrada.get("tenencias")
    if tenencias is None:
        tenencias = (ctx.get("tenencias_valuadas") or {}).get("items") or ()
    umbral_pp = float(
        entrada.get("umbral_rebalanceo_pp")
        or entrada.get("umbralRebalanceoPp")
        or (perfil.get("limites") or {}).get("umbral_rebalanceo_pp")
        or 5.0
    )

    multibroker = compras_multibroker(
        modo,
        filas,
        aporte_raw,
        ctx["precios"],
        brokers=brokers_de(entrada),
        principal=comisiones.get("principal"),
        planes=planes_broker,
        plan_defecto=plan_broker,
        catalogo_costos=comisiones.get("catalogo"),
        comisiones_propias=comisiones.get("propias") or (),
        tarifario=comisiones.get("tarifario") or (),
        lotes=ctx.get("lotes"),
        tenencias=tenencias,
        umbral_rebalanceo_pp=umbral_pp,
    )
    compras_res = multibroker["compras"]

    # OG-1: la ganancia es la del aporte, con los pesos de lo que realmente se compra (no los del objetivo).
    pesos_compra, motivo_sd = pesos_de_compra(compras_res["compras"], filas, aporte_raw)
    escenarios, real = plan_ctx.get("escenarios"), plan_ctx.get("real")
    contra = (
        evaluar_contra_inflacion(
            escenarios,
            pesos_compra,
            real,
            fuente=(plan_ctx.get("procedencia") or {}).get("fuente_inflacion"),
        )
        if pesos_compra is not None and escenarios and real
        else None
    )
    ganancia = ganancia_esperada(
        aporte_raw,
        contra,
        plazo_meses=plan_ctx.get("meses"),
        justificado=bool(plan_ctx.get("justificado", True)),
        motivo_sd=motivo_sd,
        fecha_paquete=(plan_ctx.get("procedencia") or {}).get("fecha_paquete"),
    )

    resultado_oficial: dict[str, Any] = {
        "horizonte": horizonte,
        "justificado": bool(plan_ctx.get("justificado", True)),
        "motivo_plan": str(plan_ctx.get("motivo") or ""),
        "filas": filas,
        "pesos_por_clase": weights,
        "pesos_de_compra": pesos_compra,
        "recortes": recortes,
        "recortes_detalle": recortes_detalle,
        "infracciones": infracciones,
        "riesgo": riesgo,
        "ganancia": ganancia,
        "compras": compras_res,
        "brokers": multibroker["brokers"],
        "brokers_todos": multibroker["todos"],
        "costos_por_broker": multibroker["costos_por_broker"],
        "broker_elegido": multibroker["broker_elegido"],
        "broker_elegido_incierto": multibroker["elegido_incierto"],
        "brokers_empatados": multibroker["empatados"],
        "brokers_inciertos_que_podrian_ganar": inciertos_que_podrian_ganar(
            [c for c in multibroker["costos_por_broker"] if c["total_ars"] is not None], multibroker["broker_elegido"]
        ),  # N1
        "brokers_sin_dato": multibroker["sin_dato"],
        "brokers_modo": multibroker["modo"],
        "contra_principal": multibroker["contra_principal"],
    }

    coincide = _comparar_cliente_con_oficial(resultado_cliente, resultado_oficial)
    return coincide, resultado_oficial


def _comparar_cliente_con_oficial(cliente: dict[str, Any], oficial: dict[str, Any]) -> bool:
    compras_cli = cliente.get("compras")
    if not isinstance(compras_cli, list):
        return False
    compras_py = oficial["compras"]["compras"]
    if len(compras_cli) != len(compras_py):
        return False

    for c_cli, c_py in zip(compras_cli, compras_py):
        if str(c_cli.get("ticker") or "") != str(c_py.get("ticker") or ""):
            return False
        lado_cli = str(c_cli.get("lado") or "compra")
        if lado_cli != str(c_py.get("lado") or "compra"):
            return False
        if c_cli.get("cantidad") != c_py.get("cantidad"):
            return False
        try:
            m_cli = Decimal(str(c_cli.get("monto") or "0"))
            m_py = Decimal(str(c_py.get("monto") or "0"))
        except Exception:
            return False
        if abs(m_cli - m_py) > _TOLERANCIA_MONTO:
            return False

    if "liquidez" in cliente and cliente["liquidez"] is not None:
        try:
            if (
                abs(Decimal(str(cliente["liquidez"])) - Decimal(str(oficial["compras"]["liquidez"])))
                > _TOLERANCIA_MONTO
            ):
                return False
        except Exception:
            return False

    # Lo nuevo de G24: si el cliente lo manda, tiene que coincidir (si no lo manda, no se exige).
    elegido_cli = cliente.get("broker_elegido", cliente.get("brokerElegido", _AUSENTE))
    if elegido_cli is not _AUSENTE and elegido_cli != oficial.get("broker_elegido"):
        return False
    ganancia_cli = cliente.get("ganancia_ars", cliente.get("gananciaArs", _AUSENTE))
    if ganancia_cli is not _AUSENTE:
        ganancia_py = (oficial.get("ganancia") or {}).get("ganancia_ars")
        if ganancia_py is None or ganancia_cli is None:
            if ganancia_cli != ganancia_py:
                return False
        elif abs(int(ganancia_cli) - int(ganancia_py)) > _TOLERANCIA_PESOS_GANANCIA:
            return False

    if isinstance(cliente.get("pesos_por_clase"), list):
        w_cli = cliente["pesos_por_clase"]
        w_py = oficial["pesos_por_clase"]
        if len(w_cli) != len(w_py):
            return False
        if any(abs(float(a) - float(b)) > _TOLERANCIA_PESO for a, b in zip(w_cli, w_py)):
            return False

    if isinstance(cliente.get("filas"), list):
        f_cli = cliente["filas"]
        f_py = oficial["filas"]
        if len(f_cli) != len(f_py):
            return False
        for a, b in zip(f_cli, f_py):
            if str(a.get("ticker")) != str(b.get("ticker")):
                return False
            if abs(float(a.get("peso", 0)) - float(b.get("peso", 0))) > _TOLERANCIA_PESO:
                return False

    return True
