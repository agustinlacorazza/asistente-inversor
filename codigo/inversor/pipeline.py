"""La corrida mensual: datos -> controles -> análisis -> reglas -> cartera -> proyección -> (IA) -> informe."""

import sqlite3

from . import (
    __version__,
    agentes,
    analitica,
    backtest,
    cartera,
    comun,
    db,
    gestion_planes,
    informe,
    ingesta,
    proyecciones,
    seguimiento_planes,
)
from .perfil import validar


def _precios_compra(filas, renta_variable, bonos, letras):
    """Precio en pesos de una unidad (CEDEAR) o de un nominal (bonos y letras)."""
    precios = {x["ticker"]: x["cedear"] for x in renta_variable if x["cedear"]}
    precios.update({b["ticker"]: b["precio_ars"] / 100 for b in bonos if b["precio_ars"]})
    precios.update({letra["ticker"]: letra["precio"] / 100 for letra in letras if letra["precio"]})
    return {f["ticker"]: precios.get(f["ticker"]) for f in filas}


def _para_guardar(filas, renta_variable, bonos, letras, ccl):
    """Filas de la tabla recomendaciones, con el precio de hoy para el seguimiento."""
    salida = []
    for f in filas:
        t = f["ticker"]
        if t == cartera.LIQUIDEZ:
            precio, moneda = 1.0, "ARS"
        elif f["clase"] == "bonos_usd":
            precio, moneda = next(b["precio"] for b in bonos if b["ticker"] == t), "USD"
        elif f["clase"] == "pesos":
            precio, moneda = next(letra["precio"] for letra in letras if letra["ticker"] == t), "ARS"
        else:
            precio, moneda = next((x["precio"] for x in renta_variable if x["ticker"] == t), None), "USD"
        salida.append((t, f["clase"], f["peso"] / 100, precio, moneda, ccl))
    return salida


def mensual(base, ia=False, actualizar=True, log=print, cliente=None, guardar=True, proveedor=None):
    perfil = comun.perfil()
    errores = validar(perfil)
    if errores:
        raise ValueError("Tu perfil tiene errores: " + " ".join(errores))
    sin_copia = None
    if guardar:  # antes de tocar nada
        try:
            db.respaldar(base)
        except (OSError, sqlite3.Error) as e:  # sin copia igual se genera el informe
            sin_copia = f"No se pudo hacer la copia de seguridad de la base: {e}"
    if actualizar:
        fuentes = ingesta.actualizar(base, log)
        db.guardar_foto(base, "fuentes", fuentes)
        base.commit()
    else:
        fuentes = db.leer_foto(base, "fuentes")[0] or []

    log("Revisando la calidad de los datos…")
    criticos, avisos = ingesta.chequeos(base)
    if sin_copia:
        avisos.append(sin_copia)
    avisos += [f"Fuente con problemas: {f['fuente']}. {f['detalle']}" for f in fuentes if not f["ok"]]

    log("Calculando métricas…")
    renta_variable = analitica.renta_variable(base)
    bonos, sin_analizar = analitica.bonos(base)
    if bonos and all(b["volumen"] is None for b in bonos):
        avisos.insert(
            0,
            "No se pudo comprobar la liquidez de los bonos: no registran operaciones hoy (feriado, "
            "fin de semana o mercado sin abrir). Se usan los precios del último cierre.",
        )
    pesos = analitica.pesos(base)
    log("Probando las reglas contra la historia…")
    pruebas = backtest.correr(base, perfil)

    tendencias = None
    if "tendencia" in backtest.aprobadas(pruebas):
        tendencias = {x["ticker"]: x["tendencia"] for x in renta_variable}
    if any(not b["verificado"] for b in bonos):
        avisos.append("Algunos cronogramas de bonos no están verificados contra el prospecto.")

    def construir(ajustes):
        return cartera.construir(perfil, bonos, pesos["letras"], tendencias, ajustes)

    ccl = db.leer_serie(base, "dolar:ccl")
    datos = {
        "version": __version__,
        "fecha": comun.hoy().isoformat(),
        "generado": db.ahora(),
        "criticos": criticos,
        "avisos": avisos,
        "fuentes": fuentes,
        "ccl": ccl[-1][1] if ccl else None,
        "perfil": {
            k: perfil.get(k) for k in ("es_ejemplo", "aporte_mensual_ars", "asignacion", "limites", "vehiculos")
        },
        "tablero": analitica.tablero(base),
        "renta_variable": renta_variable,
        "acciones_ar": analitica.acciones_argentinas(base),
        "bonos": bonos,
        "bonos_sin_analizar": sin_analizar,
        "pesos": pesos,
        "fondos": analitica.fondos(base),
        "backtests": pruebas,
        "series": analitica.series_graficos(base),
        "ia": None,
    }
    datos["situacion"] = informe.situacion(datos["tablero"])

    filas, recortes = ([], []) if criticos else construir([])
    datos["recomendacion"] = {"filas": filas}

    resultado_ia = None
    if ia and filas:
        try:
            resultado_ia = agentes.correr(datos, perfil, construir, base, cliente, log, proveedor)
            filas, recortes = construir(resultado_ia["ajustes"])
        except Exception as e:  # sin IA la recomendación por reglas sigue en pie
            avisos.append(f"No se pudo usar la IA: {e}")
        if resultado_ia:
            avisos.extend(resultado_ia["avisos"])
            datos["ia"] = {k: v for k, v in resultado_ia.items() if k != "sesion"}

    log("Proyectando escenarios…")
    mes = datos["fecha"][:7]
    aporte = db.aporte_del_mes(base, mes) or perfil["aporte_mensual_ars"]
    proyeccion = estres = supuestos = None
    historia = proyecciones.retornos_mensuales(base, perfil)
    con_riesgo = any(perfil["asignacion"].get(c) for c in proyecciones.RIESGO)
    if filas and (historia or not con_riesgo):  # sin acciones no hace falta historia de precios
        pesos_clase = {c["clase"]: c["peso"] for c in informe.clases(filas, perfil)}
        supuestos = proyecciones.supuestos_actuales(base, perfil, bonos, pesos, filas)
        aporte_usd = aporte / datos["ccl"]
        proyeccion = proyecciones.simular(
            historia, supuestos, pesos_clase, aporte_usd, anios=10, caminos=perfil["proyecciones"]["caminos"]
        )
        proyeccion["aporte_usd"] = aporte_usd
        estres = proyecciones.estres(historia, perfil, pesos_clase)
    datos.update(proyeccion=proyeccion, estres=estres, supuestos=supuestos)

    anteriores = db.recomendaciones_por_mes(base, antes_de=mes)
    anterior = anteriores[max(anteriores)] if anteriores else None
    compras, sin_asignar = cartera.compras(
        filas, aporte, _precios_compra(filas, renta_variable, bonos, pesos["letras"])
    )
    datos["recomendacion"] = {
        "filas": filas,
        "clases": informe.clases(filas, perfil),
        "aporte": aporte,
        "compras": compras if filas else [],
        "sin_asignar": sin_asignar if filas else 0,
        "cambios": informe.cambios(filas, anterior) if filas else [],
        "recortes": recortes,
        "explicacion": informe.explicacion(filas, perfil, pruebas, bonos, pesos["letras"]) if filas else [],
        "riesgos": informe.riesgos(filas, proyeccion, estres) if filas else [],
    }
    revisar = []
    if guardar:  # antes de armar los planes nuevos: cerrar los que vencieron y mirar los que siguen
        try:
            seguimiento_planes.cerrar_vencidos(base)
            revisar = seguimiento_planes.avisos(base)
        except Exception as e:
            avisos.append(f"No se pudo hacer el seguimiento de los planes guardados: {e}")
    log("Armando los planes a 3 y 6 meses…")
    datos["planes"] = resultado_planes = None
    try:  # si los planes fallan, el informe del mes sale igual
        resultado_planes = gestion_planes.preparar(
            base, perfil, filas or None, aporte, validar=actualizar and guardar, log=log
        )
        datos["planes"] = {**gestion_planes.para_informe(resultado_planes), "revisar": revisar}
    except Exception as e:
        avisos.append(f"No se pudieron armar los planes a 3 y 6 meses: {e}")
    if resultado_ia and datos["planes"]:
        try:
            datos["planes"]["explicacion"] = agentes.explicar_planes(datos["planes"], resultado_ia["sesion"], log)
            datos["ia"]["costo"] = resultado_ia["sesion"].costo()
        except Exception as e:
            avisos.append(f"La IA no pudo explicar los planes: {e}")

    datos["flujos"] = informe.flujos_futuros(bonos)
    datos["resumen"] = informe.resumen(datos)
    datos["estado"] = (
        "sin_recomendacion"
        if criticos
        else ("parcial" if any(not f["ok"] for f in fuentes) or (ia and not (datos["ia"] or {}).get("texto")) else "ok")
    )
    if guardar:
        log("Guardando el informe…")
        corrida = db.guardar_corrida(
            base, datos, _para_guardar(filas, renta_variable, bonos, pesos["letras"], datos["ccl"])
        )
        if resultado_ia:
            resultado_ia["sesion"].guardar(corrida)
        if resultado_planes:
            try:
                gestion_planes.persistir(base, corrida, resultado_planes)
            except sqlite3.Error as e:
                avisos.append(f"No se pudieron guardar los planes: {e}")
        datos["archivos"] = informe.guardar_archivos(datos)
    return datos
