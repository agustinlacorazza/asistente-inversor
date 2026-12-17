"""Casos de uso de lotes y checklist manual de órdenes (`v4` §4.4, solo entorno manual)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.ordenes import gasto_mensual_ba, validar_orden, validar_tolerancia
from inversor.nucleo.errores import Conflicto, ErrorConfiguracion, ErrorInversor, RegistroNoEncontrado
from inversor.nucleo.fechas import ahora_utc, hoy_ba


class OrdenesApagadas(ErrorInversor):
    """El entorno solicitado pertenece al broker automático (PPI), deshabilitado."""


class SinTopesOrdenes(Conflicto):
    """No hay topes cargados en `perfil.limites_ordenes`."""


class EstadoOrdenInvalido(Conflicto):
    """La transición de estado no es válida para la orden."""


class ValidacionOrden(ErrorConfiguracion):
    """Dato inválido o tolerancia excedida."""


def _inferir_tipo_tenencia(ticker: str, perfil_ef: dict[str, Any]) -> str:
    tk = ticker.upper()
    vehiculos = perfil_ef.get("vehiculos") or {}
    if any(tk in items for items in vehiculos.values() if isinstance(items, dict)):
        return "cedear"
    if tk.startswith(("AL", "GD", "AE", "AN", "AO", "BP", "TX", "T2", "TO")):
        return "bono"
    if tk.startswith("S"):
        return "letra"
    return "cedear"


def resumen_topes_mensuales(repo: Any, *, ahora: datetime | None = None) -> dict[str, Any]:
    """Devuelve topes cargados en perfil y consumo mensual en hora de Buenos Aires."""
    perfil_ef = cargar_perfil()
    topes = perfil_ef.get("limites_ordenes")
    ordenes_mes = repo.listar_ordenes_para_tope_mensual()
    usado = gasto_mensual_ba(ordenes_mes, ahora_utc=ahora or ahora_utc())
    max_mensual = Decimal(str(topes["max_mensual_ars"])) if topes and topes.get("max_mensual_ars") is not None else None
    restante = max(Decimal("0"), max_mensual - usado) if max_mensual is not None else None
    return {
        "topes_configurados": bool(topes),
        "max_por_orden_ars": str(topes["max_por_orden_ars"]) if topes and topes.get("max_por_orden_ars") else None,
        "max_mensual_ars": str(max_mensual) if max_mensual is not None else None,
        "tolerancia_max_pct": str(topes["tolerancia_max_pct"]) if topes and topes.get("tolerancia_max_pct") else None,
        "usado_mes_ars": f"{usado:.2f}",
        "restante_mes_ars": f"{restante:.2f}" if restante is not None else None,
    }


def crear_lote_manual(
    repo: Any,
    *,
    aprobacion_id: int,
    broker: str | None = None,
    entorno: str = "manual",
) -> dict[str, Any]:
    """Crea un lote manual en estado `borrador` a partir de una aprobación guardada."""
    if entorno != "manual":
        raise OrdenesApagadas("La ejecución directa con broker (PPI) está apagada. Usá el checklist manual.")

    aprob = repo.leer_aprobacion_decision(aprobacion_id)
    if aprob is None:
        raise RegistroNoEncontrado(f"Aprobación #{aprobacion_id} inexistente.")

    perfil_ef = cargar_perfil()
    topes = perfil_ef.get("limites_ordenes") or {}
    tol_pct = Decimal(str(topes.get("tolerancia_max_pct") or "2.0"))
    factor = tol_pct / Decimal("100")

    entrada = aprob.get("entrada") or {}
    resultado = aprob.get("resultado") or {}
    broker_ef = str(broker or entrada.get("broker") or "otro").strip() or "otro"

    items_orden: list[dict[str, Any]] = []
    for fila in resultado.get("compras") or ():
        tk = str(fila.get("ticker") or "").strip().upper()
        if not tk or tk == "LIQUIDEZ":
            continue
        cant_raw = fila.get("cantidad")
        if cant_raw is None:
            continue
        cant = int(round(float(cant_raw)))
        if cant <= 0:
            continue
        px_raw = fila.get("precio")
        if px_raw is None:
            continue
        px_ref = Decimal(str(px_raw))
        if px_ref <= Decimal("0"):
            continue
        lado = "venta" if str(fila.get("lado") or "compra") == "venta" else "compra"
        px_lim = (
            (px_ref * (Decimal("1") + factor)).quantize(Decimal("0.01"))
            if lado == "compra"
            else (px_ref * (Decimal("1") - factor)).quantize(Decimal("0.01"))
        )
        monto_est = Decimal(str(fila.get("monto") or (px_ref * cant))).quantize(Decimal("0.01"))
        costo_raw = fila.get("costo_estimado")
        costo_str = f"{Decimal(str(costo_raw)):.2f}" if costo_raw is not None else None
        items_orden.append(
            {
                "ticker": tk,
                "lado": lado,
                "cantidad": cant,
                "precio_referencia": f"{px_ref:.2f}",
                "precio_limite": f"{px_lim:.2f}",
                "tolerancia_pct": f"{tol_pct:.2f}",
                "monto_estimado": f"{monto_est:.2f}",
                "costo_estimado": costo_str,
                "clase": str(fila.get("clase") or ""),
            }
        )

    if not items_orden:
        raise ValidacionOrden("La aprobación no contiene instrumentos operables con cantidad y precio.")

    lote = repo.crear_lote_ordenes(
        corrida_id=int(aprob["corrida_id"]),
        aprobacion_id=int(aprobacion_id),
        broker=broker_ef,
        entorno="manual",
        ordenes=items_orden,
    )
    repo.registrar_auditoria(
        "ordenes.lote_creado",
        f"lote:{lote['id']}",
        {"aprobacion_id": int(aprobacion_id), "broker": broker_ef, "ordenes": len(lote["ordenes"])},
    )
    return lote


def actualizar_precio_borrador(
    repo: Any,
    orden_id: int,
    *,
    precio_limite: str | Decimal,
) -> dict[str, Any]:
    """Actualiza el precio límite de una orden mientras permanezca en `borrador` dentro de tolerancia."""
    orden = repo.leer_orden_v4(orden_id)
    if orden is None:
        raise RegistroNoEncontrado(f"Orden #{orden_id} inexistente.")
    if orden["estado"] != "borrador":
        raise EstadoOrdenInvalido("Solo se puede editar el precio mientras la orden está en borrador.")

    try:
        nuevo_px = Decimal(str(precio_limite)).quantize(Decimal("0.01"))
    except Exception as exc:
        raise ValidacionOrden("Precio límite inválido.") from exc

    perfil_ef = cargar_perfil()
    topes = perfil_ef.get("limites_ordenes") or {}
    tol_pct = Decimal(str(topes.get("tolerancia_max_pct") or orden["tolerancia_pct"]))
    px_ref = Decimal(str(orden["precio_referencia"]))
    if not validar_tolerancia(orden["lado"], nuevo_px, px_ref, tol_pct):
        raise ValidacionOrden(
            f"El precio límite $ {nuevo_px} supera la tolerancia permitida ({tol_pct}%) sobre $ {px_ref}."
        )

    act = repo.agregar_evento_orden_v4(
        orden_id,
        estado="borrador",
        detalle={
            "accion": "precio_actualizado",
            "precio_limite": f"{nuevo_px:.2f}",
            "precio_referencia": f"{px_ref:.2f}",
        },
    )
    repo.registrar_auditoria(
        "ordenes.precio_actualizado",
        f"orden:{orden_id}",
        {"precio_limite": f"{nuevo_px:.2f}"},
    )
    return act  # type: ignore[return-value]


def ejecutar_orden_manual(
    repo: Any,
    orden_id: int,
    *,
    cantidad: int,
    precio: str | Decimal,
    ahora: datetime | None = None,
) -> dict[str, Any]:
    """Marca una orden manual como `ejecutada_manual`, registra operación y actualiza `tenencias`."""
    orden = repo.leer_orden_v4(orden_id)
    if orden is None:
        raise RegistroNoEncontrado(f"Orden #{orden_id} inexistente.")
    if orden["estado"] != "borrador":
        raise EstadoOrdenInvalido(f"La orden está en estado '{orden['estado']}' y no se puede confirmar de nuevo.")

    perfil_ef = cargar_perfil()
    topes = perfil_ef.get("limites_ordenes")
    if not topes:
        raise SinTopesOrdenes("Definí tus topes en Configuración / Perfil antes de confirmar órdenes.")

    if cantidad <= 0:
        raise ValidacionOrden("La cantidad ejecutada debe ser positiva.")
    try:
        px_ej = Decimal(str(precio)).quantize(Decimal("0.01"))
    except Exception as exc:
        raise ValidacionOrden("El precio ejecutado no es válido.") from exc

    monto_ej = (px_ej * Decimal(cantidad)).quantize(Decimal("0.01"))
    px_ref = Decimal(str(orden["precio_referencia"]))
    ordenes_mes = repo.listar_ordenes_para_tope_mensual()
    val = validar_orden(
        monto_ars=monto_ej,
        lado=orden["lado"],
        precio_limite=px_ej,
        precio_referencia=px_ref,
        topes=topes,
        ordenes_mes=ordenes_mes,
        ahora_utc=ahora or ahora_utc(),
    )
    if not val.ok:
        if val.codigo == "sin_topes":
            raise SinTopesOrdenes(val.mensaje or "Faltan topes de órdenes.")
        raise ValidacionOrden(val.mensaje or "La orden incumple los límites configurados.")

    fecha_hoy = hoy_ba().isoformat()
    broker = str(orden.get("broker") or "otro")
    tipo_op = "compra" if orden["lado"] == "compra" else "venta"
    tipo_ten = _inferir_tipo_tenencia(orden["ticker"], perfil_ef)
    cant_delta = float(cantidad) if orden["lado"] == "compra" else -float(cantidad)

    op_id = repo.registrar_operacion_manual(
        fecha=fecha_hoy,
        broker=broker,
        ticker=orden["ticker"],
        operacion=tipo_op,
        cantidad=float(cantidad),
        precio=float(px_ej),
        moneda="ARS",
        comision=float(orden["costo_estimado"]) if orden.get("costo_estimado") is not None else None,
        origen="orden_manual",
        corrida_id=orden.get("corrida_id"),
    )
    ten = repo.agregar_tenencia_cartera(
        fecha=fecha_hoy,
        broker=broker,
        ticker=orden["ticker"],
        tipo=tipo_ten,
        cantidad=cant_delta,
        moneda="ARS",
        origen="orden_manual",
        precio_promedio=f"{px_ej:.2f}",
    )
    act = repo.agregar_evento_orden_v4(
        orden_id,
        estado="ejecutada_manual",
        detalle={
            "cantidad_ejecutada": int(cantidad),
            "precio_ejecutado": f"{px_ej:.2f}",
            "monto_ejecutado": f"{monto_ej:.2f}",
            "operacion_id": op_id,
            "tenencia_id": int(ten["id"]),
        },
    )
    repo.registrar_auditoria(
        "ordenes.ejecutada_manual",
        f"orden:{orden_id}",
        {"ticker": orden["ticker"], "cantidad": int(cantidad), "precio": f"{px_ej:.2f}", "operacion_id": op_id},
    )
    return act  # type: ignore[return-value]


def cancelar_orden(
    repo: Any,
    orden_id: int,
    *,
    motivo: str = "",
) -> dict[str, Any]:
    """Registra evento `cancelada` (y reverso contable si estaba `ejecutada_manual`, sin borrar filas)."""
    orden = repo.leer_orden_v4(orden_id)
    if orden is None:
        raise RegistroNoEncontrado(f"Orden #{orden_id} inexistente.")
    if orden["estado"] == "cancelada":
        raise EstadoOrdenInvalido("La orden ya fue cancelada.")

    detalle_can: dict[str, Any] = {"motivo": str(motivo or "").strip() or "Cancelada por la persona"}
    if orden["estado"] == "ejecutada_manual":
        ev_ej = next((e for e in reversed(orden["eventos"]) if e["estado"] == "ejecutada_manual"), None)
        det_ej = (ev_ej or {}).get("detalle") or {}
        cant_inv = int(det_ej.get("cantidad_ejecutada") or orden["cantidad"])
        px_inv = float(det_ej.get("precio_ejecutado") or orden["precio_limite"])
        lado_inv = "venta" if orden["lado"] == "compra" else "compra"
        fecha_hoy = hoy_ba().isoformat()
        broker = str(orden.get("broker") or "otro")
        perfil_ef = cargar_perfil()
        op_rev_id = repo.registrar_operacion_manual(
            fecha=fecha_hoy,
            broker=broker,
            ticker=orden["ticker"],
            operacion=lado_inv,
            cantidad=float(cant_inv),
            precio=px_inv,
            moneda="ARS",
            comision=None,
            origen="cancelacion_orden_manual",
            corrida_id=orden.get("corrida_id"),
        )
        ten_rev = repo.agregar_tenencia_cartera(
            fecha=fecha_hoy,
            broker=broker,
            ticker=orden["ticker"],
            tipo=_inferir_tipo_tenencia(orden["ticker"], perfil_ef),
            cantidad=-float(cant_inv) if orden["lado"] == "compra" else float(cant_inv),
            moneda="ARS",
            origen="cancelacion_orden_manual",
            precio_promedio=f"{px_inv:.2f}",
        )
        detalle_can["operacion_reversa_id"] = op_rev_id
        detalle_can["tenencia_reversa_id"] = int(ten_rev["id"])

    act = repo.agregar_evento_orden_v4(orden_id, estado="cancelada", detalle=detalle_can)
    repo.registrar_auditoria("ordenes.cancelada", f"orden:{orden_id}", detalle_can)
    return act  # type: ignore[return-value]
