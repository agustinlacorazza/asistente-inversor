"""Rutas de brokers, comisiones y cálculo de costos (`13` §9, `16` §2.10, T25)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from fastapi import APIRouter

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.comunes import BrokerId, ProcedenciaAPI, a_momento
from inversor.api.esquemas.costos import (
    BrokerResumenAPI,
    ClaseCosto,
    ComisionesEfectivasAPI,
    ComisionPropiaPedido,
    ComisionPropiaResp,
    DesgloseCostoAPI,
    ListaBrokersAPI,
    ParteCosto,
    PedidoCosto,
    RespuestaCosto,
)
from inversor.api.esquemas.tarifarios import (
    PedidoActualizarTarifarios,
    RespuestaActualizarTarifariosAPI,
    RespuestaConfirmacionTarifaAPI,
    RespuestaTarifariosAPI,
)
from inversor.config.carga import config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.costos import broker_mas_barato, costo_operacion

router = APIRouter(tags=["costos"])

_BROKERS_PERMITIDOS = frozenset(("balanz", "cocos", "iol", "bull", "ppi", "ieb", "otro"))


def _proc_a_api(proc: Any) -> ProcedenciaAPI:
    if isinstance(proc, dict):
        fuente = str(proc.get("fuente") or "catalogo")
        ref = str(proc.get("referencia") or "")
        fd = proc.get("fecha_dato")
        metodo = str(proc.get("metodo") or "directo")
    else:
        fuente = str(getattr(proc, "fuente", "catalogo"))
        ref = str(getattr(proc, "referencia", ""))
        fd = getattr(proc, "fecha_dato", None)
        metodo = str(getattr(proc, "metodo", "directo"))
    fecha_dato = date.fromisoformat(fd) if isinstance(fd, str) and fd else (fd if isinstance(fd, date) else None)
    if metodo not in ("directo", "calculado", "copia_local", "usuario"):
        metodo = "directo"
    return ProcedenciaAPI(
        fuente=fuente,
        referencia=ref,
        fecha_dato=fecha_dato,
        obtenido=None,
        metodo=metodo,  # type: ignore[arg-type]
        insumos=[],
    )


def _parte_a_api(parte: Any) -> ParteCosto:
    return ParteCosto(
        valor_ars=parte.valor_ars,
        fraccion=float(parte.fraccion) if parte.fraccion is not None else None,
        procedencia=_proc_a_api(parte.procedencia),
    )


@router.get("/api/v1/brokers", response_model=ListaBrokersAPI)
def listar_brokers() -> ListaBrokersAPI:
    cat = config("comisiones")
    perfil = cargar_perfil()
    brokers_cfg = perfil.get("brokers") or {}
    seleccionados = [b for b in brokers_cfg.get("seleccionados") or () if b in _BROKERS_PERMITIDOS]
    principal = brokers_cfg.get("principal")
    principal_ok = principal if principal in _BROKERS_PERMITIDOS else None
    items: list[BrokerResumenAPI] = []
    for b_id, b_info in (cat.get("brokers") or {}).items():
        if b_id not in _BROKERS_PERMITIDOS:
            continue
        items.append(
            BrokerResumenAPI(
                id=b_id,  # type: ignore[arg-type]
                nombre=str(b_info.get("nombre") or b_id),
                planes=list((b_info.get("planes") or {}).keys()),
                verificado=b_info.get("verificado"),
                url_oficial=b_info.get("url_oficial"),
                seleccionado=b_id in seleccionados,
                es_principal=b_id == principal_ok,
                tiene_ordenes=(b_id == "ppi"),
            )
        )
    return ListaBrokersAPI(
        brokers=items,
        principal=principal_ok,  # type: ignore[arg-type]
        seleccionados=seleccionados,  # type: ignore[arg-type]
    )


@router.get("/api/v1/comisiones", response_model=ComisionesEfectivasAPI)
def obtener_comisiones() -> ComisionesEfectivasAPI:
    cat = config("comisiones")
    mercado = cat.get("mercado") or {}
    iva_raw = (mercado.get("iva_pct") or {}).get("valor")
    iva_frac = round(float(iva_raw) / 100.0, 6) if iva_raw is not None else None
    derechos = {
        k: (round(float(v["pct"]) / 100.0, 6) if v.get("pct") is not None else None)
        for k, v in (mercado.get("derechos") or {}).items()
    }
    repo = deps.abrir_repositorio()
    try:
        filas = repo.listar_comisiones_persona()
    finally:
        repo.cerrar()
    propias = [
        ComisionPropiaResp(
            id=int(f["id"]),
            broker=f["broker"],
            plan=str(f["plan"]),
            clase=f["clase"],
            campo=str(f["campo"]),
            valor=f["valor"],
            desde=date.fromisoformat(str(f["desde"])),
            nota=str(f["nota"]),
            creado=a_momento(f["creado"]),  # type: ignore[arg-type]
        )
        for f in filas
    ]
    return ComisionesEfectivasAPI(iva_pct=iva_frac, derechos=derechos, propias=propias, catalogo=cat)


@router.put("/api/v1/comisiones/{broker}/{clase}", response_model=ComisionPropiaResp)
def guardar_comision_propia(broker: BrokerId, clase: ClaseCosto, pedido: ComisionPropiaPedido) -> ComisionPropiaResp:
    repo = deps.abrir_repositorio()
    try:
        fila = repo.agregar_comision_persona(
            broker=broker,
            plan=pedido.plan,
            clase=clase,
            campo=pedido.campo,
            valor=pedido.valor,
            desde=pedido.desde.isoformat(),
            nota=pedido.nota,
        )
        repo.registrar_auditoria(
            "comision_propia",
            f"{broker}/{clase}/{pedido.campo}",
            {"plan": pedido.plan, "desde": pedido.desde.isoformat()},
        )
        return ComisionPropiaResp(
            id=int(fila["id"]),
            broker=broker,
            plan=pedido.plan,
            clase=clase,
            campo=pedido.campo,
            valor=fila["valor"],
            desde=pedido.desde,
            nota=pedido.nota,
            creado=a_momento(fila["creado"]),  # type: ignore[arg-type]
        )
    finally:
        repo.cerrar()


@router.post("/api/v1/comisiones/{broker}/verificacion")
def verificar_comisiones_broker(broker: BrokerId) -> dict[str, object]:
    repo = deps.abrir_repositorio()
    try:
        ev = repo.registrar_auditoria("verificacion_comisiones", f"broker:{broker}", {})
        return {"ok": True, "broker": broker, "momento": ev["momento"]}
    finally:
        repo.cerrar()


@router.post("/api/v1/costos/calculo", response_model=RespuestaCosto)
def calcular_costos(pedido: PedidoCosto) -> RespuestaCosto:
    cat = config("comisiones")
    perfil = cargar_perfil()
    brokers_cfg = perfil.get("brokers") or {}
    elegidos = [b for b in (brokers_cfg.get("seleccionados") or ()) if b in _BROKERS_PERMITIDOS]
    if not elegidos:
        elegidos = [b for b in (cat.get("brokers") or ()) if b in _BROKERS_PERMITIDOS]
    planes_map = dict(brokers_cfg.get("planes") or {})
    repo = deps.abrir_repositorio()
    try:
        propias = tuple(repo.listar_comisiones_persona())
    finally:
        repo.cerrar()

    desgloses: list[DesgloseCostoAPI] = []
    for b_id in elegidos:
        plan_b = planes_map.get(b_id) or next(
            iter(((cat.get("brokers") or {}).get(b_id) or {}).get("planes") or {"estandar": {}})
        )
        d = costo_operacion(
            Decimal(pedido.monto_ars),
            b_id,
            plan_b,
            pedido.clase,
            pedido.lado,
            cat,
            comisiones_propias=propias,
        )
        desgloses.append(
            DesgloseCostoAPI(
                broker=b_id,  # type: ignore[arg-type]
                plan=d.plan,
                clase=pedido.clase,
                lado=pedido.lado,
                monto_ars=d.monto_ars,
                comision=_parte_a_api(d.comision),
                derechos=_parte_a_api(d.derechos),
                iva=_parte_a_api(d.iva),
                total_ars=d.total_ars,
                total_fraccion=float(d.total_fraccion) if d.total_fraccion is not None else None,
                minimo_actuo=d.minimo_actuo,
                incierto=d.incierto,
                motivo_sd=d.motivo_sd,
            )
        )
    mejor, _ = broker_mas_barato(
        Decimal(pedido.monto_ars),
        elegidos,
        planes_map,
        pedido.clase,
        pedido.lado,
        cat,
        comisiones_propias=propias,
    )
    return RespuestaCosto(desgloses=desgloses, mas_barato=mejor if mejor in _BROKERS_PERMITIDOS else None)  # type: ignore[arg-type]


@router.get("/api/v1/costos/tarifarios", response_model=RespuestaTarifariosAPI)
def leer_tarifarios() -> RespuestaTarifariosAPI:
    """Qué tarifa de cada broker se usa hoy, de qué fecha es y qué avisos tiene (sin descargar nada)."""
    repo = deps.abrir_repositorio()
    try:
        return RespuestaTarifariosAPI.model_validate(deps.estado_tarifarios_ahora(repo))
    finally:
        repo.cerrar()


@router.post("/api/v1/costos/tarifarios/actualizar", response_model=RespuestaActualizarTarifariosAPI)
def actualizar_tarifarios(pedido: PedidoActualizarTarifarios | None = None) -> RespuestaActualizarTarifariosAPI:
    """«Actualizar tarifas»: baja IOL, PPI y Bull, valida y guarda. Un fallo de un broker no detiene a los demás."""
    repo = deps.abrir_repositorio()
    try:
        res = deps.actualizar_tarifarios_ahora(
            repo, brokers=list(pedido.brokers) if pedido and pedido.brokers else None
        )
        repo.registrar_auditoria(
            "tarifas.actualizar", "tarifarios", {"brokers": [r["broker"] for r in res["resultados"]]}
        )
        return RespuestaActualizarTarifariosAPI.model_validate(res)
    finally:
        repo.cerrar()


@router.post("/api/v1/costos/tarifarios/{broker}/confirmacion", response_model=RespuestaConfirmacionTarifaAPI)
def confirmar_tarifario(broker: BrokerId) -> RespuestaConfirmacionTarifaAPI:
    """Confirma la última lectura retenida de un broker (cambió más de 50 % o una bandera): desde ahí se usa."""
    repo = deps.abrir_repositorio()
    try:
        hecha = deps.confirmar_tarifario_broker(repo, broker)
        if hecha is None:
            raise ErrorAPI(
                "estado_invalido",
                409,
                "No hay una tarifa retenida para confirmar",
                "Este broker no tiene una tarifa retenida.",
            )
        return RespuestaConfirmacionTarifaAPI(
            broker=broker,
            confirmada=True,
            estado=RespuestaTarifariosAPI.model_validate(deps.estado_tarifarios_ahora(repo)),
        )
    finally:
        repo.cerrar()
