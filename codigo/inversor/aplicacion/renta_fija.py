"""Casos de uso de renta fija ampliada, flujos con procedencia y verificaciones (`v4` §4.1)."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from inversor.aplicacion.mercado import pesos as mercado_pesos
from inversor.config.carga import config
from inversor.dominio.renta_fija.dollar_linked import analizar_dollar_linked
from inversor.dominio.renta_fija.duales import analizar_dual
from inversor.dominio.renta_fija.flujos import flujos as flujos_soberano
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.dominio.renta_fija.indexados import analizar_cer, analizar_tasa_variable
from inversor.dominio.renta_fija.rendimiento import analizar as analizar_soberano
from inversor.nucleo.fechas import hoy as hoy_actual


def _normalizar_ley(ley_cfg: str | None) -> str | None:
    if ley_cfg == "local":
        return "ar"
    if ley_cfg in ("ar", "ny"):
        return ley_cfg
    return None


def _buscar_precio(
    panel_bonos: dict[str, Any], panel_letras: dict[str, Any], ticker: str
) -> tuple[float | None, float | None]:
    for sufijo in ("D", ""):
        it = panel_bonos.get(f"{ticker}{sufijo}")
        if isinstance(it, dict) and it.get("c"):
            return float(it["c"]), float(it["v"]) if it.get("v") is not None else None
    it_l = panel_letras.get(ticker)
    if isinstance(it_l, dict) and it_l.get("c"):
        return float(it_l["c"]), float(it_l["v"]) if it_l.get("v") is not None else None
    return None, None


def _metricas_ampliado(
    repo: Any,
    ticker: str,
    cfg: dict[str, Any],
    precio: float | None,
    liq: date,
    feriados: list[str],
) -> tuple[str, dict[str, Any]]:
    fuente = cfg.get("fuente")
    flujos_def = cfg.get("flujos") or []
    if not fuente or not flujos_def:
        return "sin_cronograma", {"aviso": "Sin análisis: falta el cronograma"}
    if precio is None or precio <= 0:
        return "sin_precio", {"aviso": "Sin precio de cierre disponible"}
    idx = cfg.get("indexacion")
    if idx == "cer":
        cer = repo.leer_serie("bcra:cer")
        if not cer:
            return "sin_precio", {"aviso": "Sin serie CER del BCRA"}
        return "analizado", analizar_cer(ticker, cfg, precio, liq, cer, feriados)
    if idx in ("tamar", "badlar"):
        tasa = repo.leer_serie(f"bcra:{idx}") or repo.leer_serie("bcra:tamar")
        if not tasa:
            return "sin_precio", {"aviso": f"Sin serie {idx.upper()} del BCRA"}
        return "analizado", analizar_tasa_variable(ticker, cfg, precio, liq, tasa)
    if idx == "dual_tamar_fija":
        tamar = repo.leer_serie("bcra:tamar")
        if not tamar:
            return "sin_precio", {"aviso": "Sin serie TAMAR del BCRA"}
        return "analizado", analizar_dual(ticker, cfg, precio, liq, tamar)
    if idx == "a3500":
        fx = repo.leer_serie("bcra:mayorista") or repo.leer_serie("dolar:oficial")
        if not fx:
            return "sin_precio", {"aviso": "Sin serie dólar oficial A3500"}
        return "analizado", analizar_dollar_linked(ticker, cfg, precio, liq, fx)
    return "sin_cronograma", {"aviso": "Sin análisis: falta el cronograma"}


def _armar_catalogo_instrumentos(repo: Any, hoy: date | None = None) -> tuple[list[dict[str, Any]], date]:
    dia = hoy or hoy_actual()
    datos_bonos = config("bonos")
    feriados = list(datos_bonos.get("feriados_fijos") or [])
    liq = liquidacion(dia, feriados)
    panel_bonos, fecha_bonos = repo.leer_foto("arg_bonds")
    panel_bonos = panel_bonos or {}
    panel_letras, fecha_letras = repo.leer_foto("arg_notes")
    panel_letras = panel_letras or {}
    _, fecha_letras_ad = repo.leer_foto("letras")
    letras_lista = (mercado_pesos(repo, hoy=dia) or {}).get("letras") or []

    fuente_soberanos = datos_bonos.get("_fuente")
    items: list[dict[str, Any]] = []

    for ticker, bcfg in sorted((datos_bonos.get("bonos") or {}).items()):
        cron = (datos_bonos.get("cronogramas") or {}).get(bcfg["cronograma"], {})
        cot = panel_bonos.get(f"{ticker}D")
        venc = cron.get("cupones", [[None]])[-1][0]
        if cot and cot.get("c"):
            met = analizar_soberano(ticker, float(cot["c"]), liq, datos_bonos)
            estado = "analizado"
            items.append(
                {
                    "ticker": ticker,
                    "tipo": "bono_usd",
                    "emisor": "República Argentina",
                    "ley": _normalizar_ley(bcfg.get("ley")),
                    "moneda_emision": "USD",
                    "moneda_pago": "USD",
                    "indexacion": "ninguna",
                    "vencimiento": venc,
                    "lamina_minima": "1",
                    "estado": estado,
                    "fuente_prospecto": fuente_soberanos,
                    "precio": float(cot["c"]),
                    "volumen": float(cot["v"]) if cot.get("v") is not None else None,
                    "tir": met["tir"],
                    "duracion": met["duracion"],
                    "paridad": met["paridad"],
                    "valor_tecnico": met["residual"] + met["corrido"],
                    "tem": None,
                    "tna": None,
                    "aviso": None if cron.get("verificado") else "Cronograma pendiente de cotejo palabra por palabra",
                    "procedencia": {
                        "fuente": "data912 / prospecto",
                        "referencia": str(fuente_soberanos or "bonos.json"),
                        "fecha_dato": fecha_bonos or liq.isoformat(),
                        "obtenido": None,
                        "metodo": "calculado",
                    },
                }
            )
        else:
            items.append(
                {
                    "ticker": ticker,
                    "tipo": "bono_usd",
                    "emisor": "República Argentina",
                    "ley": _normalizar_ley(bcfg.get("ley")),
                    "moneda_emision": "USD",
                    "moneda_pago": "USD",
                    "indexacion": "ninguna",
                    "vencimiento": venc,
                    "lamina_minima": "1",
                    "estado": "sin_precio",
                    "fuente_prospecto": fuente_soberanos,
                    "precio": None,
                    "volumen": None,
                    "tir": None,
                    "duracion": None,
                    "paridad": None,
                    "valor_tecnico": None,
                    "tem": None,
                    "tna": None,
                    "aviso": "Sin cotización en USD disponible",
                    "procedencia": None,
                }
            )

    for ticker, cfg in sorted((datos_bonos.get("instrumentos_ampliados") or {}).items()):
        precio, volumen = _buscar_precio(panel_bonos, panel_letras, ticker)
        estado, met = _metricas_ampliado(repo, ticker, cfg, precio, liq, feriados)
        items.append(
            {
                "ticker": ticker,
                "tipo": cfg["tipo"],
                "emisor": cfg["emisor"],
                "ley": cfg.get("ley"),
                "moneda_emision": cfg["moneda_emision"],
                "moneda_pago": cfg["moneda_pago"],
                "indexacion": cfg["indexacion"],
                "vencimiento": cfg.get("vencimiento"),
                "lamina_minima": cfg.get("lamina_minima"),
                "estado": estado,
                "fuente_prospecto": cfg.get("fuente"),
                "precio": precio,
                "volumen": volumen,
                "tir": met.get("tir"),
                "duracion": met.get("duracion"),
                "paridad": met.get("paridad"),
                "valor_tecnico": met.get("valor_tecnico"),
                "tem": None,
                "tna": None,
                "aviso": met.get("aviso"),
                "procedencia": {
                    "fuente": str(cfg.get("fuente") or "bonos.json"),
                    "referencia": ticker,
                    "fecha_dato": fecha_bonos or liq.isoformat(),
                    "obtenido": None,
                    "metodo": "calculado" if estado == "analizado" else "citado",
                },
            }
        )

    for let in letras_lista:
        tkr = str(let.get("ticker") or "").strip()
        if not tkr:
            continue
        fv_str = str(let.get("vence") or "")[:10]
        dias = let.get("dias")
        cot_l = panel_letras.get(tkr) if isinstance(panel_letras, dict) else None
        px = float(cot_l["c"]) if isinstance(cot_l, dict) and cot_l.get("c") else None
        items.append(
            {
                "ticker": tkr,
                "tipo": "letra",
                "emisor": "Tesoro Nacional",
                "ley": "ar",
                "moneda_emision": "ARS",
                "moneda_pago": "ARS",
                "indexacion": "ninguna",
                "vencimiento": fv_str or None,
                "lamina_minima": "1",
                "estado": "analizado",
                "fuente_prospecto": "ArgentinaDatos / BYMA",
                "precio": px,
                "volumen": float(let.get("volumen") or 0) or None,
                "tir": let.get("tea"),
                "duracion": round(float(dias) / 365.0, 4) if dias and float(dias) > 0 else None,
                "paridad": None,
                "valor_tecnico": None,
                "tem": let.get("tem"),
                "tna": let.get("tna"),
                "aviso": None,
                "procedencia": {
                    "fuente": "argentinadatos",
                    "referencia": tkr,
                    "fecha_dato": fecha_letras_ad or fecha_letras or dia.isoformat(),
                    "obtenido": None,
                    "metodo": "calculado",
                },
            }
        )

    repo.sincronizar_instrumentos(items)
    return items, liq


def listar_instrumentos(repo: Any, *, tipo: str | None = None, hoy: date | None = None) -> dict[str, Any]:
    items, liq = _armar_catalogo_instrumentos(repo, hoy=hoy)
    filtrados = [it for it in items if not tipo or it["tipo"] == tipo]
    pendientes = [it["ticker"] for it in items if it["estado"] == "sin_cronograma"]
    return {
        "fecha_liquidacion": liq.isoformat(),
        "items": filtrados,
        "pendientes_cronograma": pendientes,
    }


def obtener_flujos_instrumento(repo: Any, ticker: str, *, hoy: date | None = None) -> dict[str, Any] | None:
    dia = hoy or hoy_actual()
    datos_bonos = config("bonos")
    feriados = list(datos_bonos.get("feriados_fijos") or [])
    liq = liquidacion(dia, feriados)
    tkr = ticker.upper().strip()

    if tkr in (datos_bonos.get("bonos") or {}):
        bcfg = datos_bonos["bonos"][tkr]
        fuente = datos_bonos.get("_fuente") or "SEC 424B5"
        crudos = flujos_soberano(tkr, datos_bonos)
        filas = [
            {
                "fecha": f["fecha"].isoformat(),
                "interes": round(float(f["interes"]), 6),
                "capital": round(float(f["capital"]), 6),
                "monto": round(float(f["interes"] + f["capital"]), 6),
                "moneda": "USD",
                "procedencia": {
                    "fuente": str(fuente),
                    "referencia": f"{tkr} · cronograma {bcfg['cronograma']}",
                    "fecha_dato": dia.isoformat(),
                    "obtenido": None,
                    "metodo": "citado",
                },
            }
            for f in crudos
            if f["fecha"] >= dia
        ]
        return {
            "ticker": tkr,
            "tipo": "bono_usd",
            "emisor": "República Argentina",
            "moneda_pago": "USD",
            "indexacion": "ninguna",
            "estado": "analizado",
            "fuente_prospecto": fuente,
            "aviso": None,
            "flujos": filas,
        }

    ampliados = datos_bonos.get("instrumentos_ampliados") or {}
    if tkr in ampliados:
        cfg = ampliados[tkr]
        panel_bonos, _ = repo.leer_foto("arg_bonds")
        panel_letras, _ = repo.leer_foto("arg_notes")
        precio, _ = _buscar_precio(panel_bonos or {}, panel_letras or {}, tkr)
        estado, met = _metricas_ampliado(repo, tkr, cfg, precio or 100.0, liq, feriados)
        fuente = cfg.get("fuente")
        if estado == "sin_cronograma":
            return {
                "ticker": tkr,
                "tipo": cfg["tipo"],
                "emisor": cfg["emisor"],
                "moneda_pago": cfg["moneda_pago"],
                "indexacion": cfg["indexacion"],
                "estado": "sin_cronograma",
                "fuente_prospecto": fuente,
                "aviso": "Sin análisis: falta el cronograma",
                "flujos": [],
            }
        filas = [
            {
                "fecha": str(f["fecha"]),
                "interes": float(f.get("interes_ars") or f.get("interes_usd") or 0.0),
                "capital": float(f.get("capital_ars") or f.get("capital_usd") or 0.0),
                "monto": float(f.get("monto_ars") or 0.0),
                "moneda": cfg["moneda_pago"],
                "procedencia": {
                    "fuente": str(fuente),
                    "referencia": f"{tkr} ({cfg['indexacion']})",
                    "fecha_dato": dia.isoformat(),
                    "obtenido": None,
                    "metodo": "calculado" if f.get("supuesto") else "citado",
                },
            }
            for f in met.get("flujos", [])
        ]
        return {
            "ticker": tkr,
            "tipo": cfg["tipo"],
            "emisor": cfg["emisor"],
            "moneda_pago": cfg["moneda_pago"],
            "indexacion": cfg["indexacion"],
            "estado": estado,
            "fuente_prospecto": fuente,
            "aviso": met.get("aviso"),
            "flujos": filas,
        }

    return None


def listar_verificaciones(repo: Any) -> dict[str, Any]:
    verifs = repo.listar_verificaciones_cronograma(limite=50)
    datos_bonos = config("bonos")
    pendientes: list[dict[str, str]] = []
    for tkr, cfg in sorted((datos_bonos.get("instrumentos_ampliados") or {}).items()):
        if not cfg.get("fuente") or not cfg.get("flujos"):
            pendientes.append(
                {
                    "ticker": tkr,
                    "motivo": "Sin cronograma ni prospecto citado",
                }
            )
    ref_path = Path(__file__).resolve().parents[2] / "tests" / "unidad" / "renta_fija" / "referencias_broker.json"
    faltan_refs_broker = True
    if ref_path.exists():
        import json

        try:
            faltan_refs_broker = not bool(json.loads(ref_path.read_text(encoding="utf-8")).get("referencias"))
        except Exception:
            faltan_refs_broker = True
    return {
        "verificaciones": verifs,
        "pendientes": pendientes,
        "faltan_referencias_broker": faltan_refs_broker,
    }
