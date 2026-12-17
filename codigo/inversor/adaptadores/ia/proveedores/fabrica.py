"""Fábrica de adaptadores de proveedores IA y construcción de `PasarelaUnificada` (`15` §2-§4)."""

from __future__ import annotations

import importlib.util
from typing import Any, Callable

from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
from inversor.adaptadores.secretos.almacen_windows import AlmacenCredenciales
from inversor.aplicacion.modelos_ia import ProveedorId
from inversor.config.modelos_ia import ConfigIA

_PAQUETE_SDK: dict[str, str] = {
    "gemini": "google.genai",
    "claude": "anthropic",
    "openai": "openai",
    "openrouter": "openai",
    "local": "openai",
}


def sdk_instalado(proveedor: str) -> bool:
    """Devuelve True si el SDK oficial requerido por `proveedor` está disponible."""
    mod = _PAQUETE_SDK.get(proveedor)
    if not mod:
        return False
    return importlib.util.find_spec(mod) is not None


def crear_adaptador_proveedor(
    proveedor_id: ProveedorId,
    *,
    clave: str | None = None,
    origen: str | None = None,
    config: ConfigIA,
    cliente_fabrica: Callable[..., Any] | None = None,
) -> Any | None:
    """Instancia el adaptador oficial para `proveedor_id`, o `None` si falta su SDK."""
    if cliente_fabrica is None and not sdk_instalado(proveedor_id):
        return None
    cfg_p = config.proveedores.get(proveedor_id)
    if cfg_p is None:
        return None

    if proveedor_id == "gemini":
        from inversor.adaptadores.ia.proveedores.gemini import AdaptadorGemini

        return AdaptadorGemini(
            clave=clave or "",
            nivel=cfg_p.nivel,
            base_url=cfg_p.url_base,
            cliente_fabrica=cliente_fabrica,
        )
    if proveedor_id == "claude":
        from inversor.adaptadores.ia.proveedores.claude import AdaptadorClaude

        ori = origen if origen in ("almacen", "entorno", "sesion_ant") else "almacen"
        return AdaptadorClaude(
            clave=clave,
            origen=ori,  # type: ignore[arg-type]
            nivel=cfg_p.nivel,
            base_url=cfg_p.url_base,
            cliente_fabrica=cliente_fabrica,
        )
    if proveedor_id == "openai":
        from inversor.adaptadores.ia.proveedores.openai import AdaptadorOpenAI

        return AdaptadorOpenAI(
            clave=clave or "",
            nivel=cfg_p.nivel,
            base_url=cfg_p.url_base,
            cliente_fabrica=cliente_fabrica,
        )
    if proveedor_id == "openrouter":
        from inversor.adaptadores.ia.proveedores.openrouter import AdaptadorOpenRouter

        return AdaptadorOpenRouter(
            clave=clave or "",
            nivel=cfg_p.nivel,
            base_url=cfg_p.url_base or "https://openrouter.ai/api/v1",
            cliente_fabrica=cliente_fabrica,
        )
    if proveedor_id == "local":
        from inversor.adaptadores.ia.proveedores.local import AdaptadorLocal

        return AdaptadorLocal(
            url_base=cfg_p.url_base or "http://127.0.0.1:11434/v1",
            clave=clave,
            usar_gpu=cfg_p.usar_gpu,
            contexto_tokens=cfg_p.contexto_tokens,
            cliente_fabrica=cliente_fabrica,
        )
    return None


def crear_proveedores_disponibles(
    config: ConfigIA,
    almacen: AlmacenCredenciales,
    *,
    sesion_ant_disponible: bool = False,
    clientes_fabrica: dict[str, Callable[..., Any]] | None = None,
) -> tuple[dict[ProveedorId, Any], dict[ProveedorId, str], dict[ProveedorId, str]]:
    """Resuelve claves y arma `(proveedores, claves, origenes)` para los 5 proveedores."""
    proveedores: dict[ProveedorId, Any] = {}
    claves: dict[ProveedorId, str] = {}
    origenes: dict[ProveedorId, str] = {}
    fabricas = clientes_fabrica or {}

    for pid in ("gemini", "claude", "openai", "openrouter", "local"):
        clave, origen = almacen.resolver_clave_ia(pid, sesion_ant_disponible=sesion_ant_disponible)
        if clave:
            claves[pid] = clave  # type: ignore[index]
        if origen:
            origenes[pid] = origen  # type: ignore[index]
        try:
            adaptador = crear_adaptador_proveedor(
                pid,  # type: ignore[arg-type]
                clave=clave,
                origen=origen,
                config=config,
                cliente_fabrica=fabricas.get(pid),
            )
        except ValueError:
            adaptador = None
        if adaptador is not None:
            proveedores[pid] = adaptador  # type: ignore[index]
    return proveedores, claves, origenes


def construir_pasarela(
    config: ConfigIA,
    almacen: AlmacenCredenciales,
    repo_factory: Callable[[], Any],
    *,
    reloj: Any = None,
    on_aviso: Callable[[str, str], None] | None = None,
    cancelado_fn: Callable[[], bool] | None = None,
    trabajo_id: str | None = None,
    sesion_ant_disponible: bool = False,
    clientes_fabrica: dict[str, Callable[..., Any]] | None = None,
    on_modelo_actualizado: Callable[[ProveedorId, str, str], None] | None = None,
    perfil_hw_local: str | None = None,
) -> PasarelaUnificada:
    """Construye la `PasarelaUnificada` lista para generar, transmitir, estimar y probar."""
    proveedores, claves, origenes = crear_proveedores_disponibles(
        config,
        almacen,
        sesion_ant_disponible=sesion_ant_disponible,
        clientes_fabrica=clientes_fabrica,
    )
    return PasarelaUnificada(
        config=config,
        proveedores=proveedores,
        claves=claves,
        origenes_claves=origenes,
        repo_factory=repo_factory,
        reloj=reloj,
        on_aviso=on_aviso,
        cancelado_fn=cancelado_fn,
        trabajo_id=trabajo_id,
        on_modelo_actualizado=on_modelo_actualizado,
        perfil_hw_local=perfil_hw_local,
    )
