"""Evaluación automática del seguimiento real de recomendaciones a 1, 3, 6 y 12 meses (`v4` §4.3)."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from inversor.config.carga import config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.cartera.asignacion import LIQUIDEZ
from inversor.dominio.renta_fija.flujos import flujos as flujos_bono
from inversor.nucleo.fechas import a_fecha, sumar_meses, valor_en
from inversor.nucleo.fechas import hoy as hoy_actual

HORIZONTES_SEGUIMIENTO = (1, 3, 6, 12)
VERSION_METODO = 1
_CUATRO_DEC = Decimal("0.0001")


def _fmt_dec(val: float | None) -> str | None:
    if val is None:
        return None
    return str(Decimal(str(val)).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP))


def _valor_en_o_despues(serie: list[tuple[date, float]], fecha: date) -> tuple[date, float] | None:
    if not serie:
        return None
    v = valor_en(serie, fecha, tolerancia=15)
    if v is not None:
        # Recuperar la fecha exacta más cercana <= fecha
        for d, x in reversed(serie):
            if d <= fecha:
                return d, float(x)
    return None


def _retorno_posicion_usd(
    rec: dict[str, Any],
    fecha_ini: date,
    fecha_eval: date,
    *,
    ccl_serie: list[tuple[date, float]],
    badlar_serie: list[tuple[date, float]],
    repo: Any,
    bonos_datos: dict[str, Any],
) -> tuple[float | None, dict[str, Any]]:
    ticker = str(rec["ticker"])
    clase = str(rec["clase"])
    moneda = str(rec["moneda"])
    precio_ini = rec.get("precio")
    ccl_ini = rec.get("ccl")

    ccl_fin_par = _valor_en_o_despues(ccl_serie, fecha_eval)
    ccl_fin = ccl_fin_par[1] if ccl_fin_par else None

    if ticker == LIQUIDEZ:
        if not badlar_serie or not ccl_fin or not ccl_ini or ccl_fin <= 0 or ccl_ini <= 0:
            return None, {"ticker": ticker, "motivo": "falta serie BADLAR o CCL"}
        bad = valor_en(badlar_serie, fecha_eval) or badlar_serie[-1][1]
        dias = max(0, (fecha_eval - fecha_ini).days)
        crecimiento = (1.0 + float(bad) / 100.0 / 365.0) ** dias
        r = crecimiento * (float(ccl_ini) / ccl_fin) - 1.0
        return r, {"ticker": ticker, "fuente": "bcra:badlar + dolar:ccl", "flujos_usd": 0.0}

    if clase == "bonos_usd":
        if not precio_ini or precio_ini <= 0:
            return None, {"ticker": ticker, "motivo": f"falta precio de {ticker}"}
        serie_b = repo.leer_serie(f"bono:{ticker}", hasta=fecha_eval)
        px_fin_par = _valor_en_o_despues(serie_b, fecha_eval)
        if not px_fin_par:
            return None, {"ticker": ticker, "motivo": f"falta precio de {ticker}"}
        cobrado = 0.0
        if ticker in (bonos_datos.get("bonos") or {}):
            for fl in flujos_bono(ticker, bonos_datos):
                if fecha_ini < fl["fecha"] <= fecha_eval:
                    cobrado += float(fl["interes"]) + float(fl["capital"])
        r = (px_fin_par[1] + cobrado) / float(precio_ini) - 1.0
        return r, {
            "ticker": ticker,
            "fuente": f"bono:{ticker}",
            "fecha_cierre": px_fin_par[0].isoformat(),
            "flujos_usd": round(cobrado, 4),
        }

    if moneda == "ARS":
        serie_px = repo.leer_serie(f"px:{ticker}", hasta=fecha_eval)
        px_fin_par = _valor_en_o_despues(serie_px, fecha_eval)
        if not px_fin_par or not precio_ini or not ccl_ini or not ccl_fin or ccl_fin <= 0:
            return None, {"ticker": ticker, "motivo": f"falta precio de {ticker}"}
        r = (px_fin_par[1] / ccl_fin) / (float(precio_ini) / float(ccl_ini)) - 1.0
        return r, {"ticker": ticker, "fuente": f"px:{ticker} / dolar:ccl", "fecha_cierre": px_fin_par[0].isoformat()}

    serie_px = repo.leer_serie(f"px:{ticker}", hasta=fecha_eval)
    px_ini_par = _valor_en_o_despues(serie_px, fecha_ini)
    px_fin_par = _valor_en_o_despues(serie_px, fecha_eval)
    ini_val = px_ini_par[1] if px_ini_par else precio_ini
    if not px_fin_par or not ini_val or ini_val <= 0:
        return None, {"ticker": ticker, "motivo": f"falta precio de {ticker}"}
    r = px_fin_par[1] / float(ini_val) - 1.0
    return r, {"ticker": ticker, "fuente": f"px:{ticker}", "fecha_cierre": px_fin_par[0].isoformat()}


def _retorno_benchmark_fijo(
    fecha_ini: date,
    fecha_eval: date,
    *,
    perfil: dict[str, Any],
    repo: Any,
    ccl_serie: list[tuple[date, float]],
    badlar_serie: list[tuple[date, float]],
) -> float | None:
    vehiculos = perfil.get("vehiculos") or {}
    pesos_rv: dict[str, float] = {}
    for _, items in vehiculos.items():
        if isinstance(items, dict):
            for t, p in items.items():
                pesos_rv[t] = float(p)
    asignacion = perfil.get("asignacion") or {}
    peso_pesos = float(asignacion.get("pesos") or 0.0)
    total_w = sum(pesos_rv.values()) + peso_pesos
    if total_w <= 0:
        return None
    acum = 0.0
    cubierto = 0.0
    for ticker, w in pesos_rv.items():
        serie = repo.leer_serie(f"px:{ticker}", hasta=fecha_eval)
        ini = _valor_en_o_despues(serie, fecha_ini)
        fin = _valor_en_o_despues(serie, fecha_eval)
        if ini and fin and ini[1] > 0:
            acum += (w / total_w) * (fin[1] / ini[1] - 1.0)
            cubierto += w / total_w
    if peso_pesos > 0 and badlar_serie and ccl_serie:
        c_i = _valor_en_o_despues(ccl_serie, fecha_ini)
        c_f = _valor_en_o_despues(ccl_serie, fecha_eval)
        b_f = valor_en(badlar_serie, fecha_eval) or badlar_serie[-1][1]
        if c_i and c_f and c_f[1] > 0:
            dias = max(0, (fecha_eval - fecha_ini).days)
            r_p = ((1.0 + float(b_f) / 100.0 / 365.0) ** dias) * (c_i[1] / c_f[1]) - 1.0
            acum += (peso_pesos / total_w) * r_p
            cubierto += peso_pesos / total_w
    if cubierto < 0.5:
        return None
    return acum / cubierto


def evaluar_pendientes(repo: Any, hoy: date | None = None) -> list[dict[str, Any]]:
    """Evalúa sin red todas las corridas aprobadas que cumplieron 1, 3, 6 o 12 meses."""
    dia = hoy or hoy_actual()
    corridas = repo.listar_corridas_aprobadas_para_seguimiento()
    if not corridas:
        return []
    bonos_datos = config("bonos")
    perfil = cargar_perfil()
    ccl_serie = repo.leer_serie("dolar:ccl")
    badlar_serie = repo.leer_serie("bcra:badlar")
    spy_serie = repo.leer_serie("px:SPY")
    guardados: list[dict[str, Any]] = []

    for c in corridas:
        cid = int(c["corrida_id"])
        f_ini = a_fecha(c["fecha"])
        recs = c["recomendaciones"]
        for h in HORIZONTES_SEGUIMIENTO:
            f_eval = sumar_meses(f_ini, h)
            if f_eval > dia:
                continue
            if repo.existe_seguimiento_recomendacion(cid, h, version_metodo=VERSION_METODO):
                continue
            proc: list[dict[str, Any]] = []
            faltantes: list[str] = []
            suma_rec = 0.0
            peso_total = sum(float(r["peso"]) for r in recs) or 0.0
            if not recs or peso_total <= 0:
                faltantes.append("sin posiciones guardadas")
            else:
                for r in recs:
                    ret, detalle = _retorno_posicion_usd(
                        r,
                        f_ini,
                        f_eval,
                        ccl_serie=ccl_serie,
                        badlar_serie=badlar_serie,
                        repo=repo,
                        bonos_datos=bonos_datos,
                    )
                    proc.append(detalle)
                    if ret is None:
                        faltantes.append(str(detalle.get("motivo") or f"falta precio de {r['ticker']}"))
                    else:
                        suma_rec += (float(r["peso"]) / peso_total) * ret

            rend_rec = None if faltantes else suma_rec
            rend_fija = _retorno_benchmark_fijo(
                f_ini,
                f_eval,
                perfil=perfil,
                repo=repo,
                ccl_serie=ccl_serie,
                badlar_serie=badlar_serie,
            )
            spy_i = _valor_en_o_despues(spy_serie, f_ini)
            spy_f = _valor_en_o_despues(spy_serie, f_eval)
            rend_sp = (spy_f[1] / spy_i[1] - 1.0) if (spy_i and spy_f and spy_i[1] > 0) else None

            item = {
                "corrida_id": cid,
                "horizonte_meses": h,
                "fecha_evaluacion": f_eval.isoformat(),
                "rend_recomendada": _fmt_dec(rend_rec),
                "rend_fija": _fmt_dec(rend_fija),
                "rend_sp500": _fmt_dec(rend_sp),
                "incluye_flujos": True,
                "procedencia": proc,
                "version_metodo": VERSION_METODO,
            }
            repo.guardar_seguimiento_recomendacion(item)
            guardados.append(item)
    return guardados


def listar_seguimiento(repo: Any, *, horizonte: int = 3) -> dict[str, Any]:
    filas = repo.listar_seguimiento_recomendaciones(horizonte_meses=horizonte, version_metodo=VERSION_METODO)
    comparables = [f for f in filas if f["rend_recomendada"] is not None and f["rend_fija"] is not None]
    ganadas = sum(1 for f in comparables if Decimal(f["rend_recomendada"]) > Decimal(f["rend_fija"]))
    return {
        "horizonte": horizonte,
        "filas": filas,
        "resumen": {
            "ganadas_vs_fija": ganadas,
            "total": len(comparables),
        },
    }
