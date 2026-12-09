"""Clasificación común de errores HTTP y detalles de SDK a `ErrorLLM` (`15` §7.1, `16` §2.6)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from inversor.aplicacion.modelos_ia import ErrorLLM, TipoError


def parsear_retry_after(cabeceras: Any) -> float | None:
    if not cabeceras:
        return None
    for nombre in ("retry-after", "Retry-After"):
        valor = cabeceras.get(nombre) if hasattr(cabeceras, "get") else None
        if valor is None:
            continue
        try:
            segs = float(str(valor).strip())
            if segs >= 0:
                return segs
        except ValueError:
            pass
    return None


def _resumen_detalle(detalle: str) -> str:
    limpio = " ".join((detalle or "").split())
    if len(limpio) > 180:
        return limpio[:177] + "..."
    return limpio


def clasificar_http(
    status: int | None,
    detalle: str = "",
    *,
    retry_after_s: float | None = None,
    reinicio_cuota: datetime | None = None,
    es_openrouter: bool = False,
) -> ErrorLLM:
    texto = (detalle or "").lower()
    resumen = _resumen_detalle(detalle)
    if status in (401, 403):
        return ErrorLLM(tipo=TipoError.CLAVE, http_estado=status, mensaje_publico="La clave fue rechazada.")
    if status == 402 and es_openrouter:
        return ErrorLLM(
            tipo=TipoError.CUOTA_AGOTADA,
            http_estado=402,
            reinicio_cuota=reinicio_cuota,
            mensaje_publico="Sin crédito en OpenRouter.",
        )
    if status == 429:
        indicadores_cuota = (
            "per day",
            "daily",
            "quota",
            "insufficient_quota",
            "requests per day",
            "rpd",
            "credit",
            "billing",
            "free_tier",
        )
        if (
            any(ind in texto for ind in indicadores_cuota)
            and "per minute" not in texto
            and "rpm" not in texto
            and "tpm" not in texto
        ):
            return ErrorLLM(
                tipo=TipoError.CUOTA_AGOTADA,
                http_estado=429,
                reinicio_cuota=reinicio_cuota,
                mensaje_publico="Cuota diaria o crédito agotado.",
            )
        return ErrorLLM(
            tipo=TipoError.LIMITE_RITMO,
            http_estado=429,
            reintentar_en_s=retry_after_s,
            mensaje_publico="Límite por minuto alcanzado.",
        )
    if status in (503, 529) or "overloaded" in texto:
        return ErrorLLM(
            tipo=TipoError.SOBRECARGA,
            http_estado=status,
            reintentar_en_s=retry_after_s,
            mensaje_publico="El proveedor está saturado temporalmente.",
        )
    if status in (400, 404, 413, 422):
        msg = (
            f"Pedido rechazado por el proveedor ({status}): {resumen}"
            if resumen
            else f"Pedido rechazado por el proveedor ({status})."
        )
        return ErrorLLM(
            tipo=TipoError.PEDIDO,
            http_estado=status,
            mensaje_publico=msg,
        )
    msg_trans = (
        f"Error temporal de comunicación con el proveedor: {resumen}"
        if resumen
        else "Error temporal de comunicación con el proveedor."
    )
    return ErrorLLM(
        tipo=TipoError.TRANSITORIO,
        http_estado=status,
        reintentar_en_s=retry_after_s,
        mensaje_publico=msg_trans,
    )
