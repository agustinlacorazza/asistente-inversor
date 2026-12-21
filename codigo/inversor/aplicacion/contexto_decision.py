"""Construye la fotografía inmutable del contexto de decisión para el motor cliente (`v4` §5.2)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from inversor.aplicacion import tarifarios as app_tarifarios
from inversor.config.carga import config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.cartera.asignacion import construir, elegir_bonos, elegir_letra
from inversor.dominio.cartera.rebalanceo import mapa_ticker_a_clase, objetivos_por_clase_desde_perfil, valuar_tenencias
from inversor.dominio.planes.calculo import pesos_por_clase
from inversor.dominio.planes.decision import CLAVES_DECISION, piso_del_plan, reparto_de_decision
from inversor.dominio.planes.real import real_por_clase
from inversor.dominio.reglas.backtest import aprobadas

ETIQUETAS_VERSION = 2  # 2: `planes` por clave real (largo, moderado_3, moderado_6, alto_3, alto_6), G23

_TOLERANCIA_ALINEACION_PP = 0.01


def _huella_determinista(datos: Any) -> str:
    texto = json.dumps(datos, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def _extraer_precios_locales(corrida: dict[str, Any]) -> dict[str, float]:
    precios: dict[str, float] = {}
    for item in corrida.get("renta_variable") or ():
        tk = str(item.get("ticker") or "").upper()
        px = item.get("cedear")
        if tk and isinstance(px, (int, float)) and px > 0:
            precios[tk] = float(px)
    for b in corrida.get("bonos") or ():
        tk = str(b.get("ticker") or "").upper()
        px = b.get("precio_ars")
        if tk and isinstance(px, (int, float)) and px > 0:
            precios[tk] = float(px) / 100.0
    for letra in (corrida.get("pesos") or {}).get("letras") or ():
        tk = str(letra.get("ticker") or "").upper()
        px = letra.get("precio")
        if tk and isinstance(px, (int, float)) and px > 0:
            precios[tk] = float(px) / 100.0
    return precios


def _serializar_curva(curva_raw: Any) -> list[dict[str, Any]]:
    salida: list[dict[str, Any]] = []
    for pt in curva_raw or ():
        if isinstance(pt, dict):
            salida.append(
                {
                    "w": list(pt.get("w") or ()),
                    "esperado": float(pt.get("esperado") or 0.0),
                    "cvar": float(pt.get("cvar") or 0.0),
                }
            )
        elif isinstance(pt, (list, tuple)) and len(pt) >= 3:
            salida.append({"w": list(pt[0]), "esperado": float(pt[1]), "cvar": float(pt[2])})
    return salida


def _alineacion_largo(paquete: dict[str, Any], perfil: dict[str, Any], bonos: Any, letras: Any, tend: Any) -> dict:
    """¿La asignación estratégica de «Decidir hoy» es la que midió «Planes» a 12 meses? (diferencia máxima, pp)."""
    del_paquete = paquete.get("largo")
    try:
        filas, _ = construir(perfil, bonos, letras, tendencias=tend)
        propia = pesos_por_clase(filas)
        diferencia = max(abs(float(a) - float(b)) for a, b in zip(propia, del_paquete, strict=True))
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return {"alineado_con_planes": None, "diferencia_pp": None}
    return {"alineado_con_planes": diferencia <= _TOLERANCIA_ALINEACION_PP, "diferencia_pp": round(diferencia, 6)}


def _armar_planes_contexto(
    paquete: dict[str, Any] | None,
    perfil: dict[str, Any] | None = None,
    bonos: Any = (),
    letras: Any = (),
    tendencias: Any = None,
) -> dict[str, dict[str, Any]]:
    """Una entrada por clave real: `largo` (12 meses), `moderado_3`, `moderado_6`, `alto_3` y `alto_6`.

    Cada una usa la matriz de escenarios, los límites y los instrumentos de su plazo ("3", "6" o "12"). Una clave que el
    paquete no tiene no aparece: «Decidir hoy» propone liquidez y lo dice (nunca cae a la asignación estratégica)."""
    if not paquete or paquete.get("estado") != "ok":
        return {}
    escenarios_map = paquete.get("escenarios") or {}
    limites_map = paquete.get("limites") or {}
    frontera_map = paquete.get("frontera") or {}
    topes_map = paquete.get("topes") or {}
    dentro_map = paquete.get("dentro_de_clase") or {}
    robustez = float(paquete.get("robustez") or 0.005)

    salida: dict[str, dict[str, Any]] = {}
    for clave_plan, (nombre, meses) in CLAVES_DECISION.items():
        clave = str(meses)
        limites = (limites_map.get(nombre) or {}).get(clave)
        if not limites:
            continue
        # Si hay inflación histórica el plan se eligió y se mide en pesos reales: la interfaz usa esos escenarios.
        reales = (paquete.get("escenarios_real") or {}).get(clave)
        esc_raw = reales or escenarios_map.get(clave)
        escenarios = (
            {
                "R": esc_raw.get("R") or [],
                "p": esc_raw.get("p") or [],
                "nombres": esc_raw.get("nombres") or [],
            }
            if isinstance(esc_raw, dict) and esc_raw.get("R")
            else None
        )
        tope_info = (topes_map.get(nombre) or {}).get(clave) or {}
        curva_raw = (frontera_map.get(nombre) or {}).get(clave) or []
        real = real_por_clase(paquete, clave)
        macro = (paquete.get("macro") or {}).get(clave) or {}
        if reales:
            real = (
                paquete["esperado_real"][clave],
                {
                    "inflacion": macro.get("inflacion"),
                    "dolar": macro.get("dolar_neutro"),
                    "supuesto": macro.get("supuesto"),
                },
            )
        dentro_de_plan = (dentro_map.get(nombre) or {}).get(clave) or {}
        calendario_h = (paquete.get("calendario") or {}).get(clave) or {}
        tickers_plan = sorted({t for partes in dentro_de_plan.values() for t in partes})
        reparto = reparto_de_decision(paquete, clave_plan)
        piso = piso_del_plan(paquete, nombre, clave)
        entrada = {
            "clave": clave_plan,
            "plan": nombre,
            "meses": meses,
            "real": {"por_clase": real[0], **real[1], "en_pesos_reales": bool(reales)} if real else None,
            "horizonte": clave_plan,
            "mundo": (paquete.get("mundo") or {}).get(clave) or ("pesos_reales" if reales else "dolares"),
            "tope": float(tope_info["defecto"]) if tope_info.get("defecto") is not None else None,
            "piso": piso,
            "prob_max": tope_info.get("prob_max"),
            "tenencia_costo_meses": paquete.get("tenencia_costo_meses"),
            "robustez": (paquete.get("robustez_por_plazo") or {}).get(clave, robustez),
            "curvas": _serializar_curva(curva_raw),
            "limites": limites,
            "escenarios": escenarios,
            "pesos_clase": reparto["pesos_clase"],
            "dentro_de_clase": dentro_de_plan,
            "calendario": {t: eventos for t in tickers_plan if (eventos := calendario_h.get(t))},
            "justificado": reparto["justificado"],
            "motivo": reparto["motivo"],
            "origen": reparto["origen"],
            "procedencia": {
                "fecha_paquete": paquete.get("fecha"),
                "huella_paquete": paquete.get("huella"),
                "plazo_meses": meses,
                "fuente_inflacion": macro.get("fuente"),
                "supuesto": macro.get("supuesto"),
            },
        }
        if nombre == "largo" and perfil is not None:
            entrada.update(_alineacion_largo(paquete, perfil, bonos, letras, tendencias))
        salida[clave_plan] = entrada
    return salida


def _precios_del_paquete(paquete: dict[str, Any] | None, precios: dict[str, float]) -> None:
    """Suma los precios de los instrumentos de los planes (IBIT, acciones argentinas, bonos y letras del plazo) que la
    corrida no trae. Los de la corrida mandan."""
    if not paquete or paquete.get("estado") != "ok":
        return
    for ticker, info in sorted((paquete.get("instrumentos") or {}).items()):
        px = (info or {}).get("precio")
        if ticker and isinstance(px, (int, float)) and px > 0:
            precios.setdefault(str(ticker).upper(), float(px))


def _valuar_tenencias_contexto(
    tenencias: Sequence[dict[str, Any]],
    precios_cartera: dict[str, tuple[float, str, str]],
    precios_corrida: dict[str, float],
    corrida: dict[str, Any],
    perfil: dict[str, Any],
    universo: dict[str, Any],
) -> dict[str, Any]:
    precios_dec: dict[str, tuple[Decimal, str, str]] = {
        tk.upper(): (Decimal(str(v)), str(f), str(src))
        for tk, (v, f, src) in precios_cartera.items()
        if v is not None and v > 0
    }
    fecha_c = str(corrida.get("fecha") or "")
    for tk, px in precios_corrida.items():
        tk_u = tk.upper()
        if tk_u not in precios_dec and px > 0:
            precios_dec[tk_u] = (Decimal(str(px)), fecha_c, "corrida")

    ccl_val = corrida.get("ccl")
    if isinstance(ccl_val, (int, float)) and ccl_val > 0:
        ccl_dec = Decimal(str(ccl_val))
    elif "CCL" in precios_dec:
        ccl_dec = precios_dec["CCL"][0]
    else:
        ccl_dec = Decimal("1")

    objetivos = objetivos_por_clase_desde_perfil(perfil)
    mapa_clases = mapa_ticker_a_clase(perfil, universo)
    posiciones, desvios, total_ars, _ = valuar_tenencias(
        list(tenencias),
        precios_dec,
        mapa_clases,
        objetivos,
        ccl_dec,
    )
    items = [
        {
            "ticker": p.ticker,
            "broker": p.broker,
            "clase": p.clase,
            "cantidad": format(p.cantidad, "f"),
            "moneda": p.moneda,
            "valor_ars": format(p.valor_ars, "f") if p.valor_ars is not None else None,
        }
        for p in posiciones
    ]
    por_clase = {d.clase: format(d.peso_actual_pct, "f") for d in desvios}
    return {
        "items": items,
        "total_ars": format(total_ars, "f"),
        "por_clase": por_clase,
    }


def construir_contexto_decision(
    repo: Any,
    *,
    corrida_id: int | None = None,
    perfil: dict[str, Any] | None = None,
    catalogo_comisiones: dict[str, Any] | None = None,
    universo: dict[str, Any] | None = None,
    tenencias: Sequence[dict[str, Any]] = (),
    precios_cartera: dict[str, tuple[float, str, str]] | None = None,
    comisiones_persona: Sequence[dict[str, Any]] = (),
) -> dict[str, Any] | None:
    """Arma el contexto completo para el recálculo local en el navegador."""
    corrida = repo.leer_corrida(corrida_id) if corrida_id is not None else repo.ultima_corrida()
    if not corrida:
        return None

    cid = int(corrida["corrida"])
    perfil_cfg = dict(perfil or cargar_perfil())
    limites_perfil = dict(perfil_cfg.get("limites") or {})
    limites_perfil.setdefault("umbral_rebalanceo_pp", 5)
    perfil_out = {
        "es_ejemplo": bool(perfil_cfg.get("es_ejemplo", False)),
        "aporte_mensual_ars": perfil_cfg.get("aporte_mensual_ars"),
        "asignacion": dict(perfil_cfg.get("asignacion") or {}),
        "vehiculos": dict(perfil_cfg.get("vehiculos") or {}),
        "limites": limites_perfil,
        "bonos": dict(perfil_cfg.get("bonos") or {}),
        "pesos": dict(perfil_cfg.get("pesos") or {}),
        "brokers": dict(perfil_cfg.get("brokers") or {}),
    }

    bonos_disp = list(corrida.get("bonos") or ())
    letras_disp = list((corrida.get("pesos") or {}).get("letras") or ())
    bonos_elegidos = elegir_bonos(bonos_disp, perfil_out["bonos"]) if perfil_out["bonos"] else []
    letra_elegida = elegir_letra(letras_disp, perfil_out["pesos"]) if perfil_out["pesos"] else None

    tendencias: dict[str, bool] | None = None
    pruebas = corrida.get("backtests")
    tend_aprobada = (isinstance(pruebas, dict) and "tendencia" in aprobadas(pruebas)) or (
        isinstance(pruebas, list)
        and any(x.get("regla") == "tendencia" and x.get("estado") == "aprobada" for x in pruebas)
    )
    if tend_aprobada:
        tendencias = {
            str(x["ticker"]): bool(x["tendencia"])
            for x in corrida.get("renta_variable") or ()
            if "ticker" in x and "tendencia" in x
        }

    precios = _extraer_precios_locales(corrida)
    paquete_reg = repo.leer_paquete(cid)
    paquete = (paquete_reg or {}).get("paquete") if isinstance(paquete_reg, dict) else None
    _precios_del_paquete(paquete, precios)
    lotes = {tk: 1 for tk in precios}
    planes = _armar_planes_contexto(paquete, perfil_out, bonos_disp, letras_disp, tendencias)

    cat_com = catalogo_comisiones if catalogo_comisiones is not None else config("comisiones")
    # B5: la última tarifa bajada, validada y usada de cada broker (y los derechos de mercado de IOL como supuesto).
    tarifario: list[dict[str, Any]] = []
    tarifario_estado: dict[str, dict[str, Any]] = {}
    if hasattr(repo, "listar_tarifas_aceptadas"):
        tarifario, tarifario_estado, cat_com = app_tarifarios.tarifario_para_contexto(repo, catalogo=cat_com)
    brokers_cfg = perfil_out["brokers"]
    propias_combinadas = list(brokers_cfg.get("comisiones_propias") or ()) + list(comisiones_persona)
    comisiones = {
        "catalogo": cat_com,
        "propias": propias_combinadas,
        "seleccionados": list(brokers_cfg.get("seleccionados") or ()),
        "principal": brokers_cfg.get("principal"),
        "planes": dict(brokers_cfg.get("planes") or {}),
        "tarifario": tarifario,
        "tarifario_estado": tarifario_estado,
    }

    univ = universo if universo is not None else config("universo")
    tenencias_val = _valuar_tenencias_contexto(
        tenencias,
        precios_cartera or {},
        precios,
        corrida,
        perfil_cfg,
        univ,
    )

    payload: dict[str, Any] = {
        "corrida_id": cid,
        "fecha": str(corrida.get("fecha") or ""),
        "perfil": perfil_out,
        "tendencias": tendencias,
        "bonos_elegidos": bonos_elegidos,
        "letra_elegida": letra_elegida,
        "bonos_disponibles": bonos_disp,
        "letras_disponibles": letras_disp,
        "precios": precios,
        "lotes": lotes,
        "series_vista": dict(corrida.get("series") or {}),
        "planes": planes,
        "comisiones": comisiones,
        "tenencias_valuadas": tenencias_val,
        "etiquetas_version": ETIQUETAS_VERSION,
    }
    payload["huella"] = _huella_determinista(payload)
    return payload
