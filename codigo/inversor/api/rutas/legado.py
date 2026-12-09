"""Rutas de compatibilidad para la interfaz y el escritorio viejos (se retiran en E10).

Todas exigen la cookie nueva `inversor_sesion_<puerto>` (salvo `/api/salud`), y `/api/sesion`
nunca devuelve un token (`16` D-37, S-01..S-03).
"""

from __future__ import annotations

import logging
import re
import threading
from typing import Any

from fastapi import APIRouter, Body, Header, Query, Request, Response

from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion import mercado
from inversor.aplicacion import planes as gestion_planes
from inversor.aplicacion.trabajos import CarrilOcupado
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.proyecciones.simulacion import estres
from inversor.dominio.proyecciones.simulacion import simular as simular_proyeccion
from inversor.nucleo.errores import CorridaYaAprobada
from inversor.nucleo.fechas import hoy as hoy_actual

log = logging.getLogger("inversor")
router = APIRouter(include_in_schema=False)


def _estado_actual(repo) -> dict[str, Any] | None:
    estado = repo.ultima_corrida()
    if estado:
        estado["historial"] = mercado.seguimiento_informe(repo)
        estado["aporte_del_mes"] = _aporte_vigente(repo, hoy_actual().isoformat()[:7])
    return estado


def _aporte_vigente(repo, mes: str) -> dict[str, Any]:
    propio = repo.aporte_del_mes(mes)
    return {"mes": mes, "monto": propio or cargar_perfil()["aporte_mensual_ars"], "propio": propio is not None}


def _estado_ia() -> dict[str, Any]:
    return deps.estado_ia(cargar_perfil()["ia"])


def _validar_alta_boveda(pedido: dict[str, Any]) -> None:
    contrasena = pedido.get("contrasena")
    if not isinstance(contrasena, str) or len(contrasena.strip()) < deps.MIN_CONTRASENA:
        raise ValueError(f"La contraseña o PIN tiene que tener al menos {deps.MIN_CONTRASENA} caracteres.")
    for campo, nombre in (("preguntas", "preguntas"), ("respuestas", "respuestas")):
        lista = pedido.get(campo)
        if not isinstance(lista, list) or len(lista) != deps.CANTIDAD_PREGUNTAS:
            raise ValueError(f"Se necesitan exactamente {deps.CANTIDAD_PREGUNTAS} {nombre}.")
        if any(not isinstance(x, str) or not x.strip() for x in lista):
            raise ValueError(f"Completa las {deps.CANTIDAD_PREGUNTAS} {nombre}.")


@router.get("/api/salud")
def salud_legada(request: Request) -> dict[str, Any]:
    est = obtener_estado(request)
    return {"app": "inversor", "version": __version__, "huella": est.huella}


@router.get("/api/sesion")
def sesion_legada() -> dict[str, bool]:
    # S-01 / D-37: exige cookie y nunca devuelve tokens
    return {"ok": True}


@router.get("/api/estado")
def estado_legado() -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        return {"informe": _estado_actual(repo)}
    finally:
        repo.cerrar()


@router.get("/api/plan/paquete")
def paquete_legado(
    response: Response,
    corrida: str | None = Query(default=None),
    if_none_match: str | None = Header(default=None, alias="If-None-Match"),
) -> Any:
    if corrida is not None and not re.fullmatch(r"\d{1,12}", corrida):
        response.status_code = 400
        return {"error": "Corrida no válida."}
    repo = deps.abrir_repositorio()
    try:
        registro = repo.leer_paquete(None if corrida is None else int(corrida))
    finally:
        repo.cerrar()
    if not registro:
        response.status_code = 404
        return {"error": "Todavía no hay planes: genera el informe del mes."}
    etiqueta = f'"{registro["paquete"]["huella"]}"'
    if if_none_match == etiqueta:
        return Response(status_code=304, headers={"ETag": etiqueta, "Cache-Control": "no-cache"})
    response.headers["ETag"] = etiqueta
    response.headers["Cache-Control"] = "no-cache"
    return registro["paquete"]


@router.get("/api/planes")
def planes_legado() -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        return gestion_planes.guardados(repo)
    finally:
        repo.cerrar()


@router.get("/api/planes/{plan_id}")
def leer_plan_legado(plan_id: str, response: Response) -> dict[str, Any]:
    if not re.fullmatch(r"\d{1,12}", plan_id):
        response.status_code = 404
        return {"error": "No existe."}
    repo = deps.abrir_repositorio()
    try:
        plan = repo.leer_plan(int(plan_id))
        if not plan:
            response.status_code = 404
            return {"error": "No existe."}
        return plan
    finally:
        repo.cerrar()


@router.get("/api/ia")
def ia_estado_legado() -> dict[str, Any]:
    return _estado_ia()


@router.get("/api/ia/preguntas")
def ia_preguntas_legado(response: Response) -> dict[str, Any]:
    boveda = deps.boveda_ia()
    if not boveda.existe():
        response.status_code = 404
        return {"error": "Todavía no hay claves guardadas."}
    try:
        return {"preguntas": boveda.preguntas()}
    except deps.ErrorSecretos as exc:
        response.status_code = 400
        return {"error": str(exc)}


@router.get("/api/progreso")
def progreso_legado(request: Request) -> dict[str, Any]:
    return obtener_estado(request).gestor.estado_progreso_legado()


def _validar_ventana(pedido: dict[str, Any], response: Response) -> str | None:
    ventana = pedido.get("ventana")
    if not isinstance(ventana, str) or not 0 < len(ventana) <= 64:
        response.status_code = 400
        return None
    return ventana


@router.post("/api/latido")
def latido_legado(request: Request, response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    ventana = _validar_ventana(pedido, response)
    if ventana is None:
        return {"error": "Falta el identificador de la ventana."}
    est = obtener_estado(request)
    est.vigia.latido(ventana)
    return {"huella": est.huella}


@router.post("/api/adios")
def adios_legado(request: Request, response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    ventana = _validar_ventana(pedido, response)
    if ventana is None:
        return {"error": "Falta el identificador de la ventana."}
    obtener_estado(request).vigia.adios(ventana)
    return {}


@router.post("/api/abrir")
def abrir_legado(request: Request, _pedido: dict[str, Any] = Body(default_factory=dict)) -> dict[str, Any]:
    obtener_estado(request).vigia.esperar_ventana()
    return {}


@router.post("/api/cerrar")
def cerrar_legado(
    request: Request, response: Response, _pedido: dict[str, Any] = Body(default_factory=dict)
) -> dict[str, Any]:
    est = obtener_estado(request)
    if est.gestor.estado_progreso_legado()["corriendo"]:
        response.status_code = 409
        return {"cerrando": False}
    if est.apagar_cb is not None:
        threading.Thread(target=est.apagar_cb, daemon=True).start()
    return {"cerrando": True}


@router.post("/api/actualizar")
def actualizar_legado(request: Request, response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    elegido = pedido.get("proveedor") or None
    if elegido is not None and not deps.proveedor_valido(elegido):
        response.status_code = 400
        return {"ok": False, "error": "Proveedor de IA desconocido."}
    est = obtener_estado(request)
    try:
        creado = est.gestor.lanzar(
            "informe_mensual",
            {
                "descargar": pedido.get("actualizar", True) is not False,
                "ia": elegido if bool(pedido.get("ia")) else None,
            },
        )
        response.status_code = 202
        return {"iniciado": True, "trabajo_id": creado["trabajo_id"]}
    except CarrilOcupado:
        response.status_code = 409
        return {"iniciado": False}


@router.post("/api/planes/generar")
def generar_planes_legado(request: Request, response: Response) -> dict[str, Any]:
    try:
        obtener_estado(request).gestor.lanzar("planes", {})
        response.status_code = 202
        return {"iniciado": True}
    except CarrilOcupado:
        response.status_code = 409
        return {"iniciado": False}


@router.post("/api/planes/guardar")
def guardar_plan_legado(response: Response, pedido: Any = Body(...)) -> dict[str, Any]:
    if not isinstance(pedido, dict):
        response.status_code = 400
        return {"ok": False, "error": "El pedido tiene que ser un objeto."}
    repo = deps.abrir_repositorio()
    try:
        return gestion_planes.guardar_ajuste(repo, pedido)
    except gestion_planes.PlanInvalido as exc:
        response.status_code = 422
        return {"error": str(exc), "infracciones": exc.infracciones}
    except (ValueError, KeyError, TypeError) as exc:
        response.status_code = 400
        return {"ok": False, "error": str(exc)}
    finally:
        repo.cerrar()


@router.post("/api/aporte")
def aporte_legado(response: Response, pedido: Any = Body(...)) -> dict[str, Any]:
    if not isinstance(pedido, dict):
        response.status_code = 400
        return {"ok": False, "error": "El pedido tiene que ser un objeto."}
    mes, monto = pedido.get("mes"), pedido.get("monto")
    if not isinstance(mes, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes):
        response.status_code = 400
        return {"ok": False, "error": "El mes va como AAAA-MM."}
    if not isinstance(monto, (int, float)) or isinstance(monto, bool) or not 0 < monto < 1e10:
        response.status_code = 400
        return {"ok": False, "error": "El aporte tiene que ser mayor que cero y menor a 10.000 millones."}
    repo = deps.abrir_repositorio()
    try:
        repo.guardar_aporte(mes, float(monto))
        return _aporte_vigente(repo, mes)
    finally:
        repo.cerrar()


@router.post("/api/simular")
def simular_legado(response: Response, pedido: Any = Body(...)) -> dict[str, Any]:
    if not isinstance(pedido, dict):
        response.status_code = 400
        return {"ok": False, "error": "El pedido tiene que ser un objeto."}
    repo = deps.abrir_repositorio()
    try:
        perfil = cargar_perfil()
        estado = repo.ultima_corrida()
        if not estado or not estado.get("supuestos"):
            response.status_code = 400
            return {"ok": False, "error": "Primero genera el informe del mes."}

        def numero(nombre: str, minimo: float, maximo: float, defecto: float) -> float:
            valor = pedido.get(nombre)
            return defecto if valor in (None, "") else max(minimo, min(maximo, float(valor)))

        pesos = {c: max(0.0, float((pedido.get("pesos") or {}).get(c, 0))) for c in perfil["asignacion"]}
        supuestos = dict(estado["supuestos"])
        supuestos["prob_default"] = numero("prob_default", 0, 50, supuestos["prob_default"] * 100) / 100
        historia = mercado.retornos_mensuales(repo, perfil)
        resultado = simular_proyeccion(
            historia,
            supuestos,
            pesos,
            numero("aporte", 0, 1e9, 0),
            inicial=numero("inicial", 0, 1e12, 0),
            anios=int(numero("anios", 1, 30, 10)),
            meta=numero("meta", 0, 1e12, 0) or None,
            caminos=perfil["proyecciones"]["caminos"],
        )
        resultado["estres"] = estres(historia, perfil, pesos)
        return resultado
    except (ValueError, KeyError, TypeError) as exc:
        response.status_code = 400
        return {"ok": False, "error": str(exc)}
    finally:
        repo.cerrar()


@router.post("/api/aprobar")
def aprobar_legado(response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        try:
            ok = repo.aprobar(int(pedido["corrida"]))
        except CorridaYaAprobada as exc:
            raise ErrorAPI("ya_aprobada", 409, "Informe ya aprobado", str(exc)) from exc
        return {"aprobada": ok}
    except (ValueError, KeyError, TypeError) as exc:
        response.status_code = 400
        return {"ok": False, "error": str(exc)}
    finally:
        repo.cerrar()


@router.post("/api/ia/desbloquear")
def ia_desbloquear_legado(response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    try:
        deps.boveda_ia().desbloquear(pedido.get("contrasena"))
        return {"ok": True, "ia": _estado_ia()}
    except deps.ClaveIncorrecta as exc:
        response.status_code = 401
        return {"ok": False, "error": str(exc)}
    except (deps.ErrorSecretos, ValueError) as exc:
        response.status_code = 400
        return {"ok": False, "error": str(exc)}


@router.post("/api/ia/recuperar")
def ia_recuperar_legado(response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    try:
        deps.boveda_ia().recuperar(pedido.get("respuestas"), pedido.get("nueva_contrasena"))
        return {"ok": True, "ia": _estado_ia()}
    except deps.ClaveIncorrecta as exc:
        response.status_code = 401
        return {"ok": False, "error": str(exc)}
    except (deps.ErrorSecretos, ValueError) as exc:
        response.status_code = 400
        return {"ok": False, "error": str(exc)}


@router.post("/api/ia/probar")
def ia_probar_legado(response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    try:
        proveedor = pedido.get("proveedor")
        if not deps.proveedor_valido(proveedor):
            raise ValueError("Proveedor de IA desconocido.")
        clave_bruta = pedido.get("clave")
        if clave_bruta is not None and not isinstance(clave_bruta, str):
            raise ValueError("La clave de API tiene que ser texto.")
        clave_nueva = (clave_bruta or "").strip()
        ia_cfg = cargar_perfil()["ia"]
        if not clave_nueva:
            resultado = deps.probar_ia(proveedor, "", ia_cfg)
            return {"ok": True, "aviso": resultado["aviso"], "ia": _estado_ia()}
        boveda = deps.boveda_ia()
        estado_b = boveda.estado()
        if estado_b["disponible"]:
            if estado_b["existe"] and not estado_b["desbloqueada"]:
                raise deps.BovedaBloqueada("Desbloqueá tus claves guardadas antes de agregar una nueva.")
            if not estado_b["existe"]:
                _validar_alta_boveda(pedido)
        resultado = deps.probar_ia(proveedor, clave_nueva, ia_cfg)
        if estado_b["disponible"]:
            if not estado_b["existe"]:
                boveda.crear(
                    {proveedor: clave_nueva},
                    pedido.get("contrasena"),
                    pedido.get("preguntas"),
                    pedido.get("respuestas"),
                )
            else:
                boveda.guardar_clave(proveedor, clave_nueva)
        return {"ok": True, "aviso": resultado["aviso"], "ia": _estado_ia()}
    except deps.BovedaBloqueada as exc:
        response.status_code = 409
        return {"ok": False, "error": str(exc)}
    except (deps.ErrorIA, deps.ErrorSecretos, ValueError, TypeError) as exc:
        response.status_code = 400
        return {"ok": False, "error": str(exc)}


@router.post("/api/ia/borrar")
def ia_borrar_legado(response: Response, pedido: dict[str, Any] = Body(...)) -> dict[str, Any]:
    try:
        if pedido.get("todas") is True:
            deps.boveda_ia().borrar()
            return {"ok": True, "ia": _estado_ia()}
        proveedor = pedido.get("proveedor")
        if not deps.proveedor_valido(proveedor):
            raise ValueError("Proveedor de IA desconocido.")
        deps.boveda_ia().quitar_clave(proveedor)
        return {"ok": True, "ia": _estado_ia()}
    except (deps.ErrorSecretos, ValueError) as exc:
        response.status_code = 400
        return {"ok": False, "error": str(exc)}
