"""Enrutador de tareas a candidatos ordenados y filtros de seguridad/costo (`15` §5)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from inversor.aplicacion.modelos_ia import Capacidades, Nivel, PedidoLLM, ProveedorId
from inversor.config.modelos_ia import (
    ConfigIA,
    Destino,
    Limites,
    Precios,
    buscar_modelo_config,
    valores_arranque_nivel,
)


@dataclass(frozen=True)
class CandidatoDestino:
    proveedor: ProveedorId
    modelo: str
    nivel: Nivel
    limites: Limites
    precios: Precios | None
    capacidades: Capacidades | None
    tiene_busqueda_web: bool


def _costo_estimado_max_usd(pedido: PedidoLLM, precios: Precios | None) -> Decimal:
    if precios is None:
        return Decimal("0")
    texto_chars = sum(len(m.texto) for m in pedido.mensajes)
    est_in = Decimal(str(max(1, texto_chars // 4)))
    est_out = Decimal(str(pedido.max_tokens_salida))
    costo = est_in * precios.entrada_usd_por_millon / Decimal(
        "1000000"
    ) + est_out * precios.salida_usd_por_millon / Decimal("1000000")
    if pedido.buscar and precios.busqueda_usd_por_mil:
        costo += Decimal(str(max(1, pedido.max_busquedas))) * precios.busqueda_usd_por_mil / Decimal("1000")
    return costo


def seleccionar_candidatos(
    *,
    pedido: PedidoLLM,
    config: ConfigIA,
    proveedores: dict[ProveedorId, Any],
    huellas_claves: dict[ProveedorId, str | None],
    claves_rechazadas: set[ProveedorId],
    gasto_mes_usd: Decimal,
    esta_circuito_abierto: Any,
    esta_cuota_agotada: Any,
    motivos_descarte: dict[ProveedorId, str] | None = None,
) -> tuple[list[CandidatoDestino], bool]:
    """Devuelve `(candidatos, sin_busqueda_forzada)` filtrados según las 6 reglas de `15` §5."""
    ruta = config.rutas.get(pedido.tarea)
    destinos_crudos: list[Destino] = list(ruta.destinos) if ruta else []
    vistos = {d.proveedor for d in destinos_crudos}
    for prov_gen in config.respaldo_general:
        if prov_gen not in vistos:
            destinos_crudos.append(Destino(proveedor=prov_gen, modelo="principal"))
            vistos.add(prov_gen)

    requiere = list(ruta.requiere) if ruta else []
    if pedido.buscar and "busqueda_web" not in requiere:
        requiere.append("busqueda_web")

    def _evaluar(exigir_busqueda: bool) -> list[CandidatoDestino]:
        lista: list[CandidatoDestino] = []
        preferido_es_gratuito: bool | None = None

        for dest in destinos_crudos:
            pid = dest.proveedor
            cfg_p = config.proveedores.get(pid)
            adaptador = proveedores.get(pid)
            if cfg_p is None or not cfg_p.activo or adaptador is None:
                if motivos_descarte is not None and pid not in motivos_descarte:
                    motivos_descarte[pid] = "desactivado" if (cfg_p and not cfg_p.activo) else "no_instalado"
                continue

            if pid != "local" and not huellas_claves.get(pid):
                if motivos_descarte is not None:
                    motivos_descarte[pid] = "sin_clave"
                continue

            if pid in claves_rechazadas:
                if motivos_descarte is not None:
                    motivos_descarte[pid] = "clave_rechazada"
                continue

            if dest.modelo == "principal":
                modelo_id = cfg_p.modelo_principal or cfg_p.modelo_economico
            elif dest.modelo == "economico":
                modelo_id = cfg_p.modelo_economico or cfg_p.modelo_principal
            else:
                modelo_id = dest.modelo
            if not modelo_id:
                if motivos_descarte is not None and pid not in motivos_descarte:
                    motivos_descarte[pid] = "sin_modelo"
                continue

            modelo_cfg = buscar_modelo_config(cfg_p.modelos, modelo_id)
            caps: Capacidades | None = (modelo_cfg.capacidades if modelo_cfg else None) or adaptador.capacidades(
                modelo_id
            )

            faltan_req = False
            for cap_req in requiere:
                if cap_req == "busqueda_web" and not exigir_busqueda:
                    continue
                if not bool(getattr(caps, cap_req, False)):
                    faltan_req = True
                    break
            if faltan_req:
                continue

            if preferido_es_gratuito is None:
                preferido_es_gratuito = cfg_p.nivel == Nivel.GRATUITO
            elif preferido_es_gratuito and cfg_p.nivel == Nivel.PAGO and not config.respaldo_puede_gastar:
                continue

            destino_llave = f"{pid}/{modelo_id}"
            if esta_circuito_abierto(destino_llave):
                if motivos_descarte is not None:
                    motivos_descarte[pid] = "saturado"
                continue

            concurrencia_arr, esp_arr = valores_arranque_nivel(cfg_p.nivel)
            limites_cfg = (
                modelo_cfg.limites.get(cfg_p.nivel) if (modelo_cfg and modelo_cfg.limites) else None
            ) or Limites(concurrencia=concurrencia_arr, espaciado_min_s=esp_arr)

            huella = huellas_claves.get(pid) or "local"
            if esta_cuota_agotada(pid, huella, modelo_id, limites_cfg):
                if motivos_descarte is not None:
                    motivos_descarte[pid] = "cuota_agotada"
                continue

            precios_cfg = modelo_cfg.precios.get(cfg_p.nivel) if (modelo_cfg and modelo_cfg.precios) else None
            if cfg_p.nivel == Nivel.PAGO:
                if precios_cfg is None:
                    if motivos_descarte is not None:
                        motivos_descarte[pid] = "sin_precio"
                    continue
                est_usd = _costo_estimado_max_usd(pedido, precios_cfg)
                if gasto_mes_usd + est_usd > config.tope_mensual_usd:
                    if motivos_descarte is not None:
                        motivos_descarte[pid] = "cuota_agotada"
                    continue

            lista.append(
                CandidatoDestino(
                    proveedor=pid,
                    modelo=modelo_id,
                    nivel=cfg_p.nivel,
                    limites=limites_cfg,
                    precios=precios_cfg,
                    capacidades=caps,
                    tiene_busqueda_web=bool(caps.busqueda_web),
                )
            )
        return lista

    candidatos = _evaluar(exigir_busqueda=True)
    if candidatos:
        return candidatos, False
    if "busqueda_web" in requiere:
        sin_busq = _evaluar(exigir_busqueda=False)
        if sin_busq:
            return sin_busq, True
    return [], False
