"""Casos de uso de cartera real: importación CSV segura, valuación, rebalanceo y resultados (`05` §9)."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
from dataclasses import asdict
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from inversor.dominio.cartera import (
    calcular_resultados_recomendaciones,
    mapa_ticker_a_clase,
    objetivos_por_clase_desde_perfil,
    rebalancear_con_flujo,
    valuar_tenencias,
)
from inversor.nucleo.fechas import hoy as hoy_bsas

registro = logging.getLogger(__name__)

_COLUMNAS_PERSONALES = frozenset(
    ("titular", "nombre", "apellido", "cuenta", "nro_cuenta", "comitente", "cuit", "cuil", "dni", "cbu", "alias")
)

_ALIAS_COLUMNAS: dict[str, tuple[str, ...]] = {
    "fecha": ("fecha", "date", "dia", "fecha_operacion"),
    "broker": ("broker", "alyc", "agente", "entidad"),
    "ticker": ("ticker", "especie", "simbolo", "symbol", "activo", "instrumento"),
    "cantidad": ("cantidad", "qty", "nominales", "tenencia", "saldo", "unidades"),
    "moneda": ("moneda", "currency", "mon", "divisa"),
    "precio_promedio": ("precio_promedio", "ppc", "precio", "costo_unitario", "precio_compra"),
}


def _normalizar_numero(crudo: str) -> Decimal | None:
    limpio = crudo.strip().replace("$", "").replace("US$", "").replace("ARS", "").replace("USD", "").strip()
    if not limpio:
        return None
    if "," in limpio and "." in limpio:
        # Formato 1.234,56 -> 1234.56 ; o 1,234.56 -> 1234.56
        if limpio.rfind(",") > limpio.rfind("."):
            limpio = limpio.replace(".", "").replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
    elif "," in limpio:
        limpio = limpio.replace(",", ".")
    try:
        val = Decimal(limpio)
        return val if val.is_finite() else None
    except InvalidOperation:
        return None


def detectar_delimitador(contenido_csv: str) -> str:
    """Detecta ';' o ',' en la primera línea no vacía del CSV."""
    primera = next((ln for ln in contenido_csv.splitlines() if ln.strip()), "")
    if primera.count(";") >= primera.count(",") and ";" in primera:
        return ";"
    return ","


def sugerir_mapeo(cabeceras: list[str]) -> dict[str, str]:
    """Sugiere mapeo de columnas evitando estrictamente columnas de datos personales."""
    limpias = {c.strip().lower(): c for c in cabeceras if c.strip().lower() not in _COLUMNAS_PERSONALES}
    sugerido: dict[str, str] = {}
    for destino, candidatos in _ALIAS_COLUMNAS.items():
        for cand in candidatos:
            if cand in limpias:
                sugerido[destino] = limpias[cand]
                break
    return sugerido


def _extraer_filas_csv(contenido_csv: str) -> tuple[list[str], str, list[dict[str, str]]]:
    texto = contenido_csv.lstrip("\ufeff")
    if not texto.strip():
        return [], ",", []
    delim = detectar_delimitador(texto)
    lector = csv.DictReader(io.StringIO(texto), delimiter=delim)
    cabeceras_crudas = list(lector.fieldnames or [])
    cabeceras = [c.strip() for c in cabeceras_crudas if c and c.strip().lower() not in _COLUMNAS_PERSONALES]
    filas: list[dict[str, str]] = []
    for fila in lector:
        limpia = {
            k.strip(): (v or "").strip()
            for k, v in fila.items()
            if k is not None and k.strip().lower() not in _COLUMNAS_PERSONALES
        }
        if any(limpia.values()):
            filas.append(limpia)
    return cabeceras, delim, filas


def parsear_csv_tenencias(
    contenido_csv: str,
    mapeo: dict[str, str] | None = None,
    *,
    broker_defecto: str = "otro",
    fecha_defecto: date | None = None,
) -> dict[str, Any]:
    """Previsualiza y valida un CSV de tenencias sin guardar ni registrar datos personales."""
    huella = hashlib.sha256(contenido_csv.encode("utf-8", "replace")).hexdigest()
    cabeceras, delim, filas_crudas = _extract_ok(contenido_csv)
    mapeo_efectivo = mapeo or sugerir_mapeo(cabeceras)
    fecha_hoy = (fecha_defecto or hoy_bsas()).isoformat()

    advertencias: list[str] = []
    if not cabeceras:
        advertencias.append("El archivo CSV está vacío o no tiene encabezados válidos.")
    if "ticker" not in mapeo_efectivo or "cantidad" not in mapeo_efectivo:
        advertencias.append("Falta asignar las columnas obligatorias: ticker y cantidad.")

    filas_validas: list[dict[str, Any]] = []
    for idx, fila in enumerate(filas_crudas, start=2):
        col_tk = mapeo_efectivo.get("ticker", "")
        col_cant = mapeo_efectivo.get("cantidad", "")
        col_fecha = mapeo_efectivo.get("fecha", "")
        col_broker = mapeo_efectivo.get("broker", "")
        col_moneda = mapeo_efectivo.get("moneda", "")
        col_ppc = mapeo_efectivo.get("precio_promedio", "")

        ticker = str(fila.get(col_tk, "")).strip().upper()
        cantidad = _normalizar_numero(str(fila.get(col_cant, ""))) if col_cant else None
        if not ticker or cantidad is None or cantidad <= Decimal("0"):
            advertencias.append(f"Fila {idx}: ticker o cantidad inválidos (omitida).")
            continue

        moneda = str(fila.get(col_moneda, "") or "ARS").strip().upper()
        if moneda not in ("ARS", "USD"):
            moneda = "ARS"
        broker = str(fila.get(col_broker, "") or broker_defecto).strip().lower() or broker_defecto
        fecha_fila = str(fila.get(col_fecha, "") or fecha_hoy).strip()[:10] or fecha_hoy
        ppc = _normalizar_numero(str(fila.get(col_ppc, ""))) if col_ppc else None

        filas_validas.append(
            {
                "fila_origen": idx,
                "fecha": fecha_fila,
                "broker": broker,
                "ticker": ticker,
                "cantidad": float(cantidad),
                "moneda": moneda,
                "precio_promedio": format(ppc, "f") if ppc is not None and ppc > Decimal("0") else None,
            }
        )

    return {
        "archivo_huella": huella,
        "delimitador": delim,
        "cabeceras": cabeceras,
        "mapeo_sugerido": mapeo_efectivo,
        "filas_muestra": filas_crudas[:5],
        "filas_validas": filas_validas,
        "advertencias": advertencias[:20],
    }


def _extract_ok(contenido_csv: str) -> tuple[list[str], str, list[dict[str, str]]]:
    return _extraer_filas_csv(contenido_csv)


def armar_estado_cartera(
    *,
    tenencias: list[dict[str, Any]],
    precios_crudos: dict[str, tuple[float, str, str]],
    corridas_crudo: list[dict[str, Any]],
    series_por_ticker: dict[str, list[tuple[str, float]]],
    perfil: dict[str, Any],
    universo: dict[str, Any],
    ccl_ars: float | None,
    aporte_ars: Decimal | None = None,
    permitir_ventas: bool = False,
    fecha_referencia: date | None = None,
) -> dict[str, Any]:
    """Calcula valuación con procedencia, desvíos, rebalanceo y resultados 1/3/6/12m."""
    precios_dec = {k: (Decimal(str(v)), f, src) for k, (v, f, src) in precios_crudos.items() if v is not None and v > 0}
    ccl_dec = Decimal(str(ccl_ars)) if ccl_ars is not None and ccl_ars > 0 else Decimal("1")
    objetivos = objetivos_por_clase_desde_perfil(perfil)
    mapa_clases = mapa_ticker_a_clase(perfil, universo)

    posiciones, desvios, total_ars, total_usd = valuar_tenencias(
        tenencias, precios_dec, mapa_clases, objetivos, ccl_dec
    )

    aporte_efectivo_ars = aporte_ars if aporte_ars is not None else Decimal(str(perfil.get("aporte_mensual_ars") or 0))
    aporte_usd = (aporte_efectivo_ars / ccl_dec) if ccl_dec > Decimal("0") else Decimal("0")
    usd_clase = {d.clase: d.valor_usd for d in desvios}
    sugerencias = rebalancear_con_flujo(
        usd_clase,
        objetivos,
        aporte_usd,
        ccl_dec,
        permitir_ventas=permitir_ventas,
    )

    corridas_decod = []
    for c in corridas_crudo:
        try:
            datos_c = json.loads(str(c["json"]))
            corridas_decod.append(
                {
                    "id": c["id"],
                    "fecha": c["fecha"],
                    "recomendacion": datos_c.get("recomendacion") or {},
                }
            )
        except Exception:
            continue

    pesos_fijos = {
        tk.upper(): float(p) / 100.0
        for tickers in (perfil.get("vehiculos") or {}).values()
        if isinstance(tickers, dict)
        for tk, p in tickers.items()
    }
    resultados = calcular_resultados_recomendaciones(
        corridas_decod,
        series_por_ticker,
        pesos_fijos,
        fecha_referencia or hoy_bsas(),
    )

    return {
        "ccl_ars": format(ccl_dec, "f") if ccl_ars is not None and ccl_ars > 0 else None,
        "total_ars": format(total_ars, "f"),
        "total_usd": format(total_usd, "f"),
        "aporte_ars": format(aporte_efectivo_ars, "f"),
        "permitir_ventas": bool(permitir_ventas),
        "tenencias": [asdict(p) for p in posiciones],
        "desvios": [asdict(d) for d in desvios],
        "rebalanceo": [asdict(s) for s in sugerencias],
        "resultados": resultados,
    }
