"""Telemetría de intentos en `llamadas_ia` (sin contenido) y agregados `24h`/`30d` (`15` §9.1)."""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable


def _percentil(valores: list[int], p: float) -> int | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    if len(ordenados) == 1:
        return int(ordenados[0])
    pos = max(0, min(len(ordenados) - 1, math.ceil(p * len(ordenados)) - 1))
    return int(ordenados[pos])


def registrar_intento_telemetria(
    repo_factory: Callable[[], Any],
    *,
    momento: datetime,
    trabajo_id: str | None = None,
    proveedor: str,
    modelo: str,
    nivel: str,
    tarea: str,
    seccion: str | None = None,
    estado: str,
    tipo_error: str | None = None,
    http_estado: int | None = None,
    intento: int = 1,
    respaldo_de: str | None = None,
    desde_cache: bool = False,
    latencia_ms: int = 0,
    primer_token_ms: int | None = None,
    tokens_entrada: int = 0,
    tokens_salida: int = 0,
    entrada_cacheada: int = 0,
    busquedas: int = 0,
    costo_usd: Decimal = Decimal("0"),
    corrida_id: int | None = None,
) -> None:
    repo = repo_factory()
    try:
        repo.registrar_llamada_ia_v3(
            momento=momento.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            trabajo_id=trabajo_id,
            proveedor=proveedor,
            modelo=modelo,
            nivel=nivel,
            tarea=tarea,
            seccion=seccion,
            estado=estado,
            tipo_error=tipo_error,
            http_estado=http_estado,
            intento=intento,
            respaldo_de=respaldo_de,
            desde_cache=desde_cache,
            latencia_ms=latencia_ms,
            primer_token_ms=primer_token_ms,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
            entrada_cacheada=entrada_cacheada,
            busquedas=busquedas,
            costo_usd=float(costo_usd),
            corrida_id=corrida_id,
        )
    finally:
        repo.cerrar()


def gasto_mes_actual_usd(repo_factory: Callable[[], Any], ahora: datetime) -> Decimal:
    inicio_mes = ahora.astimezone(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    repo = repo_factory()
    try:
        filas = repo.listar_llamadas_ia_desde(inicio_mes.strftime("%Y-%m-%dT%H:%M:%SZ"))
    finally:
        repo.cerrar()
    total = Decimal("0")
    for f in filas:
        total += Decimal(str(f.get("costo_usd") or 0))
    return total


def agregar_telemetria_periodo(
    repo_factory: Callable[[], Any],
    *,
    periodo: str = "24h",
    ahora: datetime | None = None,
    cuotas_por_modelo: dict[tuple[str, str], tuple[int, int | None]] | None = None,
) -> list[dict[str, Any]]:
    ref = (ahora or datetime.now(timezone.utc)).astimezone(timezone.utc)
    delta = timedelta(days=30) if periodo == "30d" else timedelta(hours=24)
    desde_iso = (ref - delta).strftime("%Y-%m-%dT%H:%M:%SZ")

    repo = repo_factory()
    try:
        filas = repo.listar_llamadas_ia_desde(desde_iso)
    finally:
        repo.cerrar()

    grupos: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for fila in filas:
        prov = str(fila.get("proveedor") or "")
        mod = str(fila.get("modelo") or "")
        if prov and mod:
            grupos[(prov, mod)].append(fila)

    salida: list[dict[str, Any]] = []
    for (prov, mod), items in sorted(grupos.items()):
        total = len(items)
        ok_cnt = sum(1 for i in items if i["estado"] == "ok")
        latencias = [int(i["latencia_ms"] or 0) for i in items if i["estado"] == "ok"]
        e429 = sum(1 for i in items if i.get("http_estado") == 429)
        e5xx = sum(1 for i in items if i.get("http_estado") in (503, 529))
        respaldos = sum(1 for i in items if i.get("respaldo_de"))
        t_in = sum(int(i.get("tokens_entrada") or 0) for i in items)
        t_out = sum(int(i.get("tokens_salida") or 0) for i in items)
        costo = sum((Decimal(str(i.get("costo_usd") or 0)) for i in items), Decimal("0"))
        cuota_usada, cuota_limite = (cuotas_por_modelo or {}).get((prov, mod), (0, None))
        salida.append(
            {
                "proveedor": prov,
                "modelo": mod,
                "pedidos": total,
                "exito": round(ok_cnt / total, 4) if total else 0.0,
                "latencia_p50_ms": _percentil(latencias, 0.50),
                "latencia_p95_ms": _percentil(latencias, 0.95),
                "errores_429": e429,
                "errores_503_529": e5xx,
                "respaldos": respaldos,
                "tokens_entrada": t_in,
                "tokens_salida": t_out,
                "costo_usd": str(costo.quantize(Decimal("0.000001"))),
                "cuota_usada": cuota_usada,
                "cuota_limite": cuota_limite,
            }
        )
    return salida
