"""Caso de uso de la corrida mensual: datos -> controles -> análisis -> reglas -> cartera -> proyección -> IA."""

from inversor import __version__
from inversor.aplicacion import mercado, seguimiento_mensual
from inversor.aplicacion import planes as gestion_planes
from inversor.config.carga import config
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.validacion import validar_perfil
from inversor.dominio.cartera.asignacion import LIQUIDEZ, compras, construir
from inversor.dominio.costos import aplicar_costos_a_compras, broker_mas_barato, costo_operacion
from inversor.dominio.informe.textos import (
    cambios,
    clases,
    explicacion,
    flujos_futuros,
    resumen,
    riesgos,
)
from inversor.dominio.mercado.situacion import situacion
from inversor.dominio.proyecciones.simulacion import RIESGO, estres, simular
from inversor.dominio.reglas.backtest import aprobadas
from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion
from inversor.nucleo.fechas import ahora_ba
from inversor.nucleo.fechas import hoy as hoy_actual


class TrabajoCancelado(Exception):
    """Indica que el trabajo fue cancelado entre pasos."""


def _armar_costos_ia(aporte, brokers_cfg, cat_com, planes_info):
    elegidos = list(brokers_cfg.get("seleccionados") or ())
    principal = brokers_cfg.get("principal") or (elegidos[0] if elegidos else None)
    planes_map = dict(brokers_cfg.get("planes") or {})
    propias = tuple(brokers_cfg.get("comisiones_propias") or ())
    if not principal:
        return None
    nombre_p = ((cat_com.get("brokers") or {}).get(principal) or {}).get("nombre") or principal
    monto_orden = float(aporte) / 5.0
    d_p = costo_operacion(
        monto_orden,
        principal,
        planes_map.get(principal, "estandar"),
        "cedear",
        "compra",
        cat_com,
        comisiones_propias=propias,
    )
    mejor_b, d_m = broker_mas_barato(
        monto_orden, elegidos, planes_map, "cedear", "compra", cat_com, comisiones_propias=propias
    )
    ahorro_pp = None
    nombre_m = None
    if d_p.total_fraccion is not None and d_m is not None and d_m.total_fraccion is not None and mejor_b:
        ahorro_pp = float((d_p.total_fraccion - d_m.total_fraccion) * 100)
        nombre_m = ((cat_com.get("brokers") or {}).get(mejor_b) or {}).get("nombre") or mejor_b
    return {
        "broker_principal": nombre_p,
        "broker_mas_barato_cedear": nombre_m,
        "cedear": {"ahorro_mas_barato_pct": ahorro_pp},
    }


def _ahora_por_defecto():
    return ahora_ba().isoformat(timespec="seconds")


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
        if t == LIQUIDEZ:
            precio, moneda = 1.0, "ARS"
        elif f["clase"] == "bonos_usd":
            precio, moneda = next(b["precio"] for b in bonos if b["ticker"] == t), "USD"
        elif f["clase"] == "pesos":
            precio, moneda = next(letra["precio"] for letra in letras if letra["ticker"] == t), "ARS"
        else:
            precio, moneda = next((x["precio"] for x in renta_variable if x["ticker"] == t), None), "USD"
        salida.append((t, f["clase"], f["peso"] / 100, precio, moneda, ccl))
    return salida


def mensual(
    repo,
    ia=False,
    actualizar=True,
    log=print,
    cliente=None,
    guardar=True,
    proveedor=None,
    *,
    actualizar_fuentes=None,
    chequeos_datos=None,
    crear_ia=None,
    sin_seguimiento=lambda u: u,
    guardar_informe=None,
    ahora_fn=None,
    avisar=None,
    cancelado=None,
    ingestar_noticias_fn=None,
    actualizar_tarifas_fn=None,
    preparar_dossier_fn=None,
    evaluar_seguimiento_fn=None,
    evaluar_pendientes_fn=None,
):
    del ia, cliente, proveedor, crear_ia, sin_seguimiento  # La IA corre desacoplada en `analisis_ia.ejecutar`.

    def _chequear_cancelacion():
        if cancelado and cancelado():
            raise TrabajoCancelado("Cancelado por la persona.")

    def _paso(nombre, estado_p, **extra):
        if avisar is not None:
            avisar(tipo="paso", paso=nombre, estado=estado_p, **extra)

    perfil = cargar_perfil()
    archivo_perfil = "perfil_usuario.json" if (rutas.DATOS / "perfil_usuario.json").is_file() else "perfil.json"
    errores = validar_perfil(perfil, archivo=archivo_perfil)
    if errores:
        raise ErrorConfiguracion("Tu perfil tiene errores: " + " ".join(errores))
    universo = config("universo")
    bonos_datos = config("bonos")
    hoy = hoy_actual()
    sin_copia = None
    _chequear_cancelacion()
    _paso("respaldo", "empieza")
    if guardar:
        try:
            repo.respaldo()
        except Exception as e:
            sin_copia = f"No se pudo hacer la copia de seguridad de la base: {e}"
    _paso("respaldo", "termina" if guardar else "omitido")

    _chequear_cancelacion()
    _paso("descarga", "empieza")
    if actualizar:
        if actualizar_fuentes is None:
            raise RuntimeError("Falta el adaptador de fuentes para actualizar.")
        fuentes = actualizar_fuentes(repo, universo, bonos_datos, hoy, log=log)
        repo.guardar_foto("fuentes", fuentes)
        repo.commit()
        if ingestar_noticias_fn is not None:
            try:
                ingestar_noticias_fn(repo, log=log)
            except Exception as e:
                log(f"Aviso: actualización de noticias omitida ({e}).")
    else:
        fuentes = repo.leer_foto("fuentes")[0] or []
    _paso("descarga", "termina" if actualizar else "omitido")

    _chequear_cancelacion()
    _paso("tarifas", "empieza")
    avisos_tarifas = []
    if actualizar and actualizar_tarifas_fn is not None:
        log("Actualizando las tarifas de los brokers…")
        try:
            avisos_tarifas = list(actualizar_tarifas_fn(repo, log=log) or ())
        except Exception as e:  # un tarifario caído no detiene la corrida: se usa la última tarifa guardada
            log(f"Aviso: tarifas de brokers omitidas ({e}).")
            avisos_tarifas = [
                "Tarifas de brokers: no se pudieron actualizar; se usan las últimas guardadas, con su fecha."
            ]
    _paso("tarifas", "termina" if actualizar and actualizar_tarifas_fn is not None else "omitido")

    _chequear_cancelacion()
    _paso("calidad", "empieza")
    log("Revisando la calidad de los datos…")
    criticos, avisos = chequeos_datos(repo, universo, hoy) if chequeos_datos else ([], [])
    if sin_copia:
        avisos.append(sin_copia)
    avisos += [f"Fuente con problemas: {f['fuente']}. {f['detalle']}" for f in fuentes if not f["ok"]]
    avisos += avisos_tarifas
    _paso("calidad", "termina")

    _chequear_cancelacion()
    _paso("metricas", "empieza")
    log("Calculando métricas…")
    renta_variable = mercado.renta_variable(repo)
    bonos, sin_analizar = mercado.bonos(repo, hoy=hoy)
    if bonos and all(b["volumen"] is None for b in bonos):
        avisos.insert(
            0,
            "No se pudo comprobar la liquidez de los bonos: no registran operaciones hoy (feriado, "
            "fin de semana o mercado sin abrir). Se usan los precios del último cierre.",
        )
    pesos = mercado.pesos(repo, hoy=hoy)
    _paso("metricas", "termina")

    _chequear_cancelacion()
    _paso("reglas", "empieza")
    log("Probando las reglas contra la historia…")
    pruebas = mercado.backtest_correr(repo, perfil)
    _paso("reglas", "termina")

    tendencias = None
    if "tendencia" in aprobadas(pruebas):
        tendencias = {x["ticker"]: x["tendencia"] for x in renta_variable}
    if any(not b["verificado"] for b in bonos):
        avisos.append("Algunos cronogramas de bonos no están verificados contra el prospecto.")

    def armar(ajustes):
        return construir(perfil, bonos, pesos["letras"], tendencias, ajustes)

    ccl = repo.leer_serie("dolar:ccl")
    datos = {
        "version": __version__,
        "fecha": hoy.isoformat(),
        "generado": (ahora_fn or _ahora_por_defecto)(),
        "criticos": criticos,
        "avisos": avisos,
        "fuentes": fuentes,
        "ccl": ccl[-1][1] if ccl else None,
        "perfil": {
            k: perfil.get(k) for k in ("es_ejemplo", "aporte_mensual_ars", "asignacion", "limites", "vehiculos")
        },
        "tablero": mercado.tablero(repo, hoy=hoy),
        "renta_variable": renta_variable,
        "acciones_ar": mercado.acciones_argentinas(repo),
        "bonos": bonos,
        "bonos_sin_analizar": sin_analizar,
        "pesos": pesos,
        "fondos": mercado.fondos(repo),
        "backtests": pruebas,
        "series": mercado.series_graficos(repo, hoy=hoy),
        "ia": None,
    }
    datos["situacion"] = situacion(datos["tablero"])

    _chequear_cancelacion()
    _paso("cartera", "empieza")
    filas, recortes = ([], []) if criticos else armar([])
    datos["recomendacion"] = {"filas": filas}
    _paso("cartera", "termina")

    _chequear_cancelacion()
    _paso("proyeccion", "empieza")
    log("Proyectando escenarios…")
    mes = datos["fecha"][:7]
    aporte = repo.aporte_del_mes(mes) or perfil["aporte_mensual_ars"]
    proyeccion = lista_estres = supuestos = None
    historia = mercado.retornos_mensuales(repo, perfil)
    con_riesgo = any(perfil["asignacion"].get(c) for c in RIESGO)
    if filas and (historia or not con_riesgo):
        pesos_clase = {c["clase"]: c["peso"] for c in clases(filas, perfil)}
        supuestos = mercado.supuestos_actuales(repo, perfil, bonos, pesos, filas, hoy=hoy)
        aporte_usd = aporte / datos["ccl"]
        proyeccion = simular(
            historia, supuestos, pesos_clase, aporte_usd, anios=10, caminos=perfil["proyecciones"]["caminos"]
        )
        proyeccion["aporte_usd"] = aporte_usd
        lista_estres = estres(historia, perfil, pesos_clase)
    datos.update(proyeccion=proyeccion, estres=lista_estres, supuestos=supuestos)

    anteriores = repo.recomendaciones_por_mes(antes_de=mes)
    anterior = anteriores[max(anteriores)] if anteriores else None
    lista_compras, sin_asignar = compras(filas, aporte, _precios_compra(filas, renta_variable, bonos, pesos["letras"]))
    brokers_cfg = perfil.get("brokers") or {}
    if filas and brokers_cfg.get("seleccionados"):
        cat_com = config("comisiones")
        res_costos = aplicar_costos_a_compras(lista_compras, filas, brokers_cfg, cat_com)
        lista_compras = res_costos["compras_actualizadas"]
        avisos.extend(res_costos["avisos"])
        datos["costos_ia"] = _armar_costos_ia(aporte, brokers_cfg, cat_com, datos.get("planes"))
    datos["recomendacion"] = {
        "filas": filas,
        "clases": clases(filas, perfil),
        "aporte": aporte,
        "compras": lista_compras if filas else [],
        "sin_asignar": sin_asignar if filas else 0,
        "cambios": cambios(filas, anterior) if filas else [],
        "recortes": recortes,
        "explicacion": explicacion(filas, perfil, pruebas, bonos, pesos["letras"]) if filas else [],
        "riesgos": riesgos(filas, proyeccion, lista_estres) if filas else [],
    }
    _paso("proyeccion", "termina")

    revisar = []
    if guardar:
        try:
            gestion_planes.cerrar_vencidos(repo, hoy=hoy)
            seguimiento_mensual.actualizar(repo, hoy=hoy)
            revisar = gestion_planes.avisos_planes(repo, hoy=hoy)
        except Exception as e:
            avisos.append(f"No se pudo hacer el seguimiento de los planes guardados: {e}")

    _chequear_cancelacion()
    _paso("planes", "empieza")
    log("Armando los planes a 3 y 6 meses…")
    datos["planes"] = resultado_planes = None
    try:
        resultado_planes = gestion_planes.preparar(
            repo, perfil, filas or None, aporte, validar=actualizar and guardar, log=log, hoy=hoy
        )
        datos["planes"] = {**gestion_planes.para_informe(resultado_planes), "revisar": revisar}
    except Exception as e:
        avisos.append(f"No se pudieron armar los planes a 3 y 6 meses: {e}")
    _paso("planes", "termina")

    datos["flujos"] = flujos_futuros(bonos, bonos_datos, hoy=hoy)
    datos["resumen"] = resumen(datos)
    datos["estado"] = "sin_recomendacion" if criticos else ("parcial" if any(not f["ok"] for f in fuentes) else "ok")
    _chequear_cancelacion()
    _paso("guardado", "empieza")
    if guardar:
        log("Guardando el informe…")
        corrida = repo.guardar_corrida(
            datos, _para_guardar(filas, renta_variable, bonos, pesos["letras"], datos["ccl"])
        )
        if preparar_dossier_fn is not None:
            try:
                preparar_dossier_fn(repo, corrida, datos)
            except Exception as e:
                log(f"Aviso: no se pudo preparar el dossier del Observatorio ({e}).")
        if evaluar_seguimiento_fn is not None:
            try:
                evaluar_seguimiento_fn(repo, corrida, datos)
            except Exception as e:
                log(f"Aviso: no se pudo evaluar el seguimiento de señales ({e}).")
        if evaluar_pendientes_fn is not None:
            try:
                evaluar_pendientes_fn(repo, hoy=hoy)
            except Exception as e:
                log(f"Aviso: no se pudo evaluar el seguimiento de recomendaciones ({e}).")
        if resultado_planes:
            try:
                gestion_planes.persistir(repo, corrida, resultado_planes)
            except Exception as e:
                avisos.append(f"No se pudieron guardar los planes: {e}")
        if guardar_informe is not None:
            datos["archivos"] = guardar_informe(datos)
    _paso("guardado", "termina" if guardar else "omitido")
    return datos
