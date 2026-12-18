"""Rutas `/api/v1/planes`, `/api/v1/aportes` y `/api/v1/simulaciones`."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Header, Query, Response

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.planes import (
    AporteAPI,
    MiPlanAPI,
    PedidoAporte,
    PedidoCalculoPlan,
    PedidoGuardarPlan,
    PedidoSimulacion,
    RespuestaEstrategiasAmpliadasAPI,
    RespuestaSeguimientoAPI,
    ResultadoPlanesListaAPI,
)
from inversor.aplicacion import mercado, seguimiento_mensual
from inversor.aplicacion import planes as gestion_planes
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.proyecciones.simulacion import estres
from inversor.dominio.proyecciones.simulacion import simular as simular_proyeccion

router = APIRouter(tags=["planes"])


@router.get("/api/v1/planes/paquete")
def obtener_paquete(
    response: Response,
    corrida: int | None = Query(default=None, ge=1),
    if_none_match: str | None = Header(default=None, alias="If-None-Match"),
) -> Any:
    repo = deps.abrir_repositorio()
    try:
        registro = repo.leer_paquete(corrida)
    finally:
        repo.cerrar()
    if not registro:
        raise ErrorAPI(
            "no_encontrado", 404, "Sin paquete de planes", "Todavía no hay planes: generá un informe primero."
        )
    huella = registro["paquete"].get("huella") or "sin-huella"
    etiqueta = f'"{huella}"'
    if if_none_match == etiqueta:
        return Response(status_code=304, headers={"ETag": etiqueta, "Cache-Control": "no-cache"})
    response.headers["ETag"] = etiqueta
    response.headers["Cache-Control"] = "no-cache"
    return registro["paquete"]


def _a_pedido_legado(pedido: PedidoCalculoPlan) -> dict[str, Any]:
    manual_pct = {k: v * 100.0 for k, v in pedido.manual.items()} if pedido.manual else None
    return {
        "plan": pedido.plan,
        "horizonte": pedido.horizonte,
        "monto": float(pedido.monto),
        "tope": float(pedido.tope) if pedido.tope is not None else None,
        "manual": manual_pct,
        "huella": pedido.huella,
    }


@router.post("/api/v1/planes/calculo")
def calcular_plan(pedido: PedidoCalculoPlan) -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        vigente = repo.leer_paquete()
        if not vigente or vigente["paquete"].get("estado") != "ok":
            raise ErrorAPI("sin_informe", 409, "Sin paquete de planes", "Primero generá los planes.")
        if pedido.huella and vigente["paquete"].get("huella") != pedido.huella:
            raise ErrorAPI("paquete_viejo", 409, "Paquete desactualizado", "Recargá los datos antes de calcular.")
        datos = _a_pedido_legado(pedido)
        resultado = gestion_planes.calcular(
            vigente["paquete"],
            datos["plan"],
            datos["horizonte"],
            datos["monto"],
            tope=datos["tope"],
            manual=datos["manual"],
        )
        if resultado.get("infracciones"):
            raise ErrorAPI(
                "validacion",
                422,
                "Plan fuera de reglas",
                " ".join(x["texto"] for x in resultado["infracciones"]),
                campos={"infracciones": "; ".join(x["texto"] for x in resultado["infracciones"])},
            )
        return resultado
    finally:
        repo.cerrar()


@router.post("/api/v1/planes", status_code=201)
def guardar_plan(pedido: PedidoGuardarPlan) -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        try:
            return gestion_planes.guardar_ajuste(repo, _a_pedido_legado(pedido))
        except gestion_planes.PlanInvalido as exc:
            detalles = [x.get("texto", str(x)) if isinstance(x, dict) else str(x) for x in exc.infracciones]
            raise ErrorAPI(
                "validacion",
                422,
                "Plan fuera de reglas",
                str(exc),
                campos={"infracciones": "; ".join(detalles)},
            ) from exc
        except ValueError as exc:
            raise ErrorAPI("sin_informe", 409, "Falta informe", str(exc)) from exc
    finally:
        repo.cerrar()


@router.get("/api/v1/planes", response_model=ResultadoPlanesListaAPI)
def listar_planes() -> ResultadoPlanesListaAPI:
    repo = deps.abrir_repositorio()
    try:
        datos = gestion_planes.guardados(repo)
        return ResultadoPlanesListaAPI(**datos)
    finally:
        repo.cerrar()


@router.get("/api/v1/mi-plan", response_model=MiPlanAPI)
def mi_plan() -> MiPlanAPI:
    """El plan que la persona sigue en cada plazo, medido mes a mes contra la inflación."""
    repo = deps.abrir_repositorio()
    try:
        try:
            seguimiento_mensual.actualizar(repo)  # solo agrega los meses que ya terminaron
        except Exception:  # noqa: BLE001 - sin datos nuevos se muestra lo ya guardado
            pass
        return MiPlanAPI(tarjetas=seguimiento_mensual.mi_plan(repo))
    finally:
        repo.cerrar()


@router.get("/api/v1/planes/{plan_id}")
def leer_plan(plan_id: int) -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        plan = repo.leer_plan(plan_id)
        if not plan:
            raise ErrorAPI("no_encontrado", 404, "Plan inexistente", f"No existe el plan #{plan_id}.")
        return plan
    finally:
        repo.cerrar()


@router.get("/api/v1/aportes/{mes}", response_model=AporteAPI)
def obtener_aporte(mes: str) -> AporteAPI:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes):
        raise ErrorAPI("validacion", 422, "Mes inválido", "El mes va como AAAA-MM.", campos={"mes": "Formato AAAA-MM"})
    repo = deps.abrir_repositorio()
    try:
        propio = repo.aporte_del_mes(mes)
        monto = propio if propio is not None else cargar_perfil()["aporte_mensual_ars"]
        return AporteAPI(mes=mes, monto=Decimal(str(monto)), propio=propio is not None)
    finally:
        repo.cerrar()


@router.put("/api/v1/aportes/{mes}", response_model=AporteAPI)
def guardar_aporte(mes: str, pedido: PedidoAporte) -> AporteAPI:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes):
        raise ErrorAPI("validacion", 422, "Mes inválido", "El mes va como AAAA-MM.", campos={"mes": "Formato AAAA-MM"})
    repo = deps.abrir_repositorio()
    try:
        repo.guardar_aporte(mes, float(pedido.monto))
        repo.registrar_auditoria("guardar_aporte", f"mes:{mes}", {})
        return AporteAPI(mes=mes, monto=pedido.monto, propio=True)
    finally:
        repo.cerrar()


@router.post("/api/v1/simulaciones")
def simular(pedido: PedidoSimulacion) -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        perfil = cargar_perfil()
        estado = repo.ultima_corrida()
        if not estado or not estado.get("supuestos"):
            raise ErrorAPI("sin_informe", 409, "Sin informe previo", "Primero generá el informe del mes.")
        pesos = {c: max(0.0, float(pedido.pesos.get(c, 0.0)) * 100.0) for c in perfil["asignacion"]}
        if sum(pesos.values()) <= 0:
            raise ErrorAPI(
                "validacion",
                422,
                "Asignación vacía",
                "Indicá al menos una clase con porcentaje positivo.",
                campos={"pesos": "La asignación no puede estar vacía."},
            )
        supuestos = dict(estado["supuestos"])
        if pedido.prob_default is not None:
            supuestos["prob_default"] = float(pedido.prob_default)
        historia = mercado.retornos_mensuales(repo, perfil)
        resultado = simular_proyeccion(
            historia,
            supuestos,
            pesos,
            float(pedido.aporte),
            inicial=float(pedido.inicial),
            anios=pedido.anios,
            meta=float(pedido.meta) if pedido.meta else None,
            caminos=perfil["proyecciones"]["caminos"],
        )
        resultado["estres"] = estres(historia, perfil, pesos)
        return resultado
    finally:
        repo.cerrar()


@router.get("/api/v1/seguimiento", response_model=RespuestaSeguimientoAPI)
def listar_seguimiento_recomendaciones(
    horizonte: int = Query(default=3),
) -> RespuestaSeguimientoAPI:
    if horizonte not in (1, 3, 6, 12):
        raise ErrorAPI("validacion", 422, "Horizonte inválido", "Elegí 1, 3, 6 o 12 meses.")
    repo = deps.abrir_repositorio()
    try:
        datos = deps.listar_seguimiento_recomendaciones(repo, horizonte=horizonte)
        return RespuestaSeguimientoAPI(**datos)
    finally:
        repo.cerrar()


@router.get("/api/v1/estrategias", response_model=RespuestaEstrategiasAmpliadasAPI)
def listar_estrategias_ampliadas() -> RespuestaEstrategiasAmpliadasAPI:
    repo = deps.abrir_repositorio()
    try:
        datos = deps.correr_estrategias_ampliadas(repo)
        return RespuestaEstrategiasAmpliadasAPI(
            estrategias=datos.get("estrategias") or [],
            meses=int(datos.get("meses") or 0),
            desde=datos.get("desde"),
            nota=str(datos.get("nota") or ""),
            total_reglas_evaluadas=int(datos.get("total_reglas_evaluadas") or 0),
        )
    finally:
        repo.cerrar()
