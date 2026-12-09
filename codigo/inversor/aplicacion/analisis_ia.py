"""Caso de uso de análisis con IA desacoplado en 7 secciones fijas y variante (`14` §2-§3, `16` D-06, D-18..D-20)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Callable

from inversor.aplicacion import ia as agentes
from inversor.aplicacion import mercado
from inversor.config.carga import config
from inversor.dominio.cartera.asignacion import compras, construir
from inversor.dominio.costos import aplicar_costos_a_compras
from inversor.dominio.informe.textos import clases
from inversor.dominio.proyecciones.simulacion import RIESGO, simular
from inversor.dominio.reglas.backtest import aprobadas
from inversor.nucleo.fechas import a_fecha

_RESUMEN_PROYECCION_VACIA = None


def _delta_aplicado(objetivo: str, base_filas: list[dict], var_filas: list[dict]) -> float:
    base_por_t = {f["ticker"]: float(f["peso"]) for f in base_filas}
    var_por_t = {f["ticker"]: float(f["peso"]) for f in var_filas}
    if objetivo in base_por_t or objetivo in var_por_t:
        return round(var_por_t.get(objetivo, 0.0) - base_por_t.get(objetivo, 0.0), 2)
    base_c = sum(float(f["peso"]) for f in base_filas if f.get("clase") == objetivo)
    var_c = sum(float(f["peso"]) for f in var_filas if f.get("clase") == objetivo)
    return round(var_c - base_c, 2)


def _precios_compra_desde_datos(filas: list[dict], datos: dict) -> dict[str, Any]:
    precios = {x["ticker"]: x["cedear"] for x in datos.get("renta_variable", ()) if x.get("cedear")}
    precios.update({b["ticker"]: b["precio_ars"] / 100 for b in datos.get("bonos", ()) if b.get("precio_ars")})
    precios.update(
        {
            letra["ticker"]: letra["precio"] / 100
            for letra in datos.get("pesos", {}).get("letras", ())
            if letra.get("precio")
        }
    )
    return {f["ticker"]: precios.get(f["ticker"]) for f in filas}


def _armar_variante(
    repo: Any,
    datos: dict,
    perfil: dict,
    base_filas: list[dict],
    var_filas: list[dict],
    recortes: list[str],
    ajustes_ia: list[dict],
) -> dict[str, Any]:
    aporte = float((datos.get("recomendacion") or {}).get("aporte") or perfil["aporte_mensual_ars"])
    lista_compras, _ = compras(var_filas, aporte, _precios_compra_desde_datos(var_filas, datos))
    brokers_cfg = perfil.get("brokers") or {}
    if var_filas and brokers_cfg.get("seleccionados"):
        cat_com = config("comisiones")
        lista_compras = aplicar_costos_a_compras(lista_compras, var_filas, brokers_cfg, cat_com)["compras_actualizadas"]

    resumen_proy = _RESUMEN_PROYECCION_VACIA
    supuestos = datos.get("supuestos")
    ccl = datos.get("ccl")
    if var_filas and supuestos and ccl:
        historia = mercado.retornos_mensuales(repo, perfil) if repo is not None else {}
        con_riesgo = any(perfil["asignacion"].get(c) for c in RIESGO)
        if historia or not con_riesgo:
            pesos_clase = {c["clase"]: c["peso"] for c in clases(var_filas, perfil)}
            hoy = a_fecha(datos["fecha"])
            sup_var = (
                mercado.supuestos_actuales(
                    repo,
                    perfil,
                    datos.get("bonos", ()),
                    datos.get("pesos", {}),
                    var_filas,
                    hoy=hoy,
                )
                if repo is not None
                else supuestos
            )
            proy = simular(
                historia,
                sup_var,
                pesos_clase,
                aporte / float(ccl),
                anios=10,
                caminos=perfil["proyecciones"]["caminos"],
                semilla=7,
            )
            resumen_proy = {
                "p10": round(float(proy["p10"][-1]), 2),
                "p50": round(float(proy["p50"][-1]), 2),
                "p90": round(float(proy["p90"][-1]), 2),
                "prob_meta": proy.get("prob_meta"),
            }

    ajustes_norm = [
        {
            "objetivo": str(a["objetivo"]),
            "delta_pp_pedido": float(a["delta_pp"]),
            "delta_pp_aplicado": _delta_aplicado(str(a["objetivo"]), base_filas, var_filas),
            "motivo": str(a.get("motivo") or ""),
        }
        for a in ajustes_ia
    ]
    return {
        "ajustes": ajustes_norm,
        "filas": var_filas,
        "compras": lista_compras,
        "recortes": list(recortes),
        "proyeccion": resumen_proy,
    }


def _uso_de_roles(
    registro: list[dict], roles: tuple[str, ...]
) -> tuple[int, int, int, Decimal, str | None, str | None]:
    ent = sal = dur = 0
    costo = Decimal("0")
    prov = mod = None
    for r in registro:
        if r.get("rol") in roles:
            ent += int(r.get("entrada") or 0)
            sal += int(r.get("salida") or 0)
            dur += int(r.get("duracion_ms") or 0)
            costo += Decimal(str(r.get("costo_usd") or 0))
            prov = prov or r.get("proveedor")
            mod = mod or r.get("modelo")
    return ent, sal, dur, costo, prov, mod


def _fuentes_de(titulos: dict[str, str], urls: list[str]) -> dict[str, str]:
    return {u: titulos.get(u, "") for u in urls}


def ejecutar(
    repo: Any,
    corrida_id: int,
    datos: dict,
    perfil: dict,
    pasarela: Any,
    *,
    trabajo_id: str | None = None,
    proveedor: str | None = None,
    log: Callable[[str], Any] = print,
    avisar: Callable[..., Any] | None = None,
    cancelado: Callable[[], bool] | None = None,
    sin_seguimiento: Callable[[str], str] = lambda u: u,
) -> dict[str, Any]:
    """Ejecuta el análisis con IA sobre una corrida ya guardada y registra sus 7 secciones fijas y variante."""
    prov_id = proveedor or getattr(pasarela, "proveedor_id", None) or getattr(pasarela, "id", None)
    parametros = agentes.ajustes_ia(perfil["ia"], prov_id)
    prov_nombre_id = parametros["proveedor"]
    modelo = parametros["modelo"]

    analisis = repo.crear_analisis(
        corrida_id,
        trabajo_id=trabajo_id,
        proveedor=prov_nombre_id,
        modelo=modelo,
    )
    analisis_id = analisis["id"]
    version = analisis["version"]

    def notificar_seccion(sec: str, estado_sec: str) -> None:
        if avisar is not None:
            avisar(
                tipo="seccion_lista",
                paso=f"seccion:{sec}",
                datos={"seccion": sec, "version": version, "estado": estado_sec},
            )

    tendencias = None
    if "tendencia" in aprobadas(datos.get("backtests", {})):
        tendencias = {x["ticker"]: x["tendencia"] for x in datos.get("renta_variable", ())}

    def armar(ajustes: list[dict]) -> tuple[list[dict], list[str]]:
        return construir(perfil, datos.get("bonos", ()), datos.get("pesos", {}).get("letras", ()), tendencias, ajustes)

    base_filas, _ = armar([])
    motivo_fallo: str | None = None
    resultado_ia: dict[str, Any] | None = None
    planes_parrafos: list[str] = []

    if cancelado and cancelado():
        repo.registrar_seccion_ia(analisis_id, "costos", "no_disponible", motivo="Cancelado antes de iniciar.")
        repo.cerrar_analisis(analisis_id, "cancelado", "0")
        return repo.leer_analisis(corrida_id, version)

    try:
        resultado_ia = agentes.correr(
            datos,
            perfil,
            armar,
            repo=repo,
            adaptador=pasarela,
            log=log,
            proveedor=prov_nombre_id,
            sin_seguimiento=sin_seguimiento,
        )
        if datos.get("planes") and resultado_ia.get("texto"):
            try:
                planes_parrafos = agentes.explicar_planes(datos["planes"], resultado_ia["sesion"], log)
            except Exception as e:
                resultado_ia["avisos"].append(f"La IA no pudo explicar los planes: {e}")
    except Exception as e:
        motivo_fallo = str(e)

    if resultado_ia is None or not resultado_ia.get("texto"):
        motivo = motivo_fallo or "; ".join((resultado_ia or {}).get("avisos") or ("Sin respuesta de los analistas.",))
        for sec in ("planes", "resumen", "argentina", "mundo", "que_vigilar", "propuesta"):
            repo.registrar_seccion_ia(
                analisis_id,
                sec,
                "fallida",
                proveedor=prov_nombre_id,
                modelo=modelo,
                motivo=motivo[:250],
            )
            notificar_seccion(sec, "fallida")
        repo.registrar_seccion_ia(
            analisis_id,
            "costos",
            "no_disponible",
            motivo="La sección de costos con IA se habilita en E8b.",
        )
        notificar_seccion("costos", "no_disponible")
        costo_txt = str(Decimal(str((resultado_ia or {}).get("costo") or 0)))
        repo.cerrar_analisis(analisis_id, "fallido", costo_txt)
        return repo.leer_analisis(corrida_id, version)

    sesion = resultado_ia["sesion"]
    registro = sesion.registro
    titulos = resultado_ia.get("titulos", {})
    fuentes_por_a = resultado_ia.get("fuentes_por_analista", {})
    texto = resultado_ia["texto"]
    quitadas = resultado_ia.get("quitadas", {})

    var_filas, var_recortes = armar(resultado_ia["ajustes"])
    variante = _armar_variante(
        repo,
        datos,
        perfil,
        base_filas,
        var_filas,
        var_recortes,
        resultado_ia["ajustes"],
    )
    repo.guardar_variante_analisis(analisis_id, variante)

    def _guardar_sec(
        sec: str,
        estado_s: str,
        contenido: dict | None,
        roles_uso: tuple[str, ...],
        urls: list[str] | None = None,
        q: int = 0,
        motivo: str | None = None,
    ) -> None:
        ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(registro, roles_uso)
        repo.registrar_seccion_ia(
            analisis_id,
            sec,
            estado_s,
            contenido=contenido,
            fuentes=_fuentes_de(titulos, urls or []),
            proveedor=p_s or prov_nombre_id,
            modelo=m_s or modelo,
            duracion_ms=dur,
            tokens_entrada=ent,
            tokens_salida=sal,
            costo_usd=str(costo_s),
            quitadas=q,
            motivo=motivo,
        )
        notificar_seccion(sec, estado_s)

    # 1. planes
    if datos.get("planes") and planes_parrafos:
        _guardar_sec("planes", "lista", {"parrafos": planes_parrafos}, ("planes",))
    else:
        _guardar_sec(
            "planes",
            "no_disponible" if not datos.get("planes") else "fallida",
            None if not datos.get("planes") else {"parrafos": []},
            ("planes",),
            motivo=None if datos.get("planes") else "No hay planes generados para explicar.",
        )

    # 2. resumen
    _guardar_sec(
        "resumen",
        "lista",
        {"resumen": texto.get("resumen", []), "por_que": texto.get("por_que", [])},
        ("redactor", "redactor_correccion", "verificador"),
        q=int(quitadas.get("resumen", 0)) + int(quitadas.get("por_que", 0)),
    )

    # 3. argentina
    fuentes_ar = list(
        dict.fromkeys([*fuentes_por_a.get("analista_argentina", ()), *fuentes_por_a.get("analista_renta_fija", ())])
    )
    _guardar_sec(
        "argentina",
        "lista",
        {"mes": texto.get("argentina_mes", ""), "anio": texto.get("argentina_anio", "")},
        ("analista_argentina", "analista_renta_fija"),
        urls=fuentes_ar,
        q=int(quitadas.get("argentina_mes", 0)) + int(quitadas.get("argentina_anio", 0)),
    )

    # 4. mundo
    fuentes_mundo = list(
        dict.fromkeys([*fuentes_por_a.get("analista_mundo", ()), *fuentes_por_a.get("analista_acciones", ())])
    )
    _guardar_sec(
        "mundo",
        "lista",
        {"mes": texto.get("mundo_mes", ""), "anio": texto.get("mundo_anio", "")},
        ("analista_mundo", "analista_acciones"),
        urls=fuentes_mundo,
        q=int(quitadas.get("mundo_mes", 0)) + int(quitadas.get("mundo_anio", 0)),
    )

    # 5. que_vigilar
    _guardar_sec(
        "que_vigilar",
        "lista",
        {"que_vigilar": texto.get("que_vigilar", [])},
        ("redactor",),
        q=int(quitadas.get("que_vigilar", 0)),
    )

    # 6. costos (no disponible en E6; pasa a ser generada en E8b)
    repo.registrar_seccion_ia(
        analisis_id,
        "costos",
        "no_disponible",
        motivo="La sección de costos con IA se habilita en E8b.",
    )
    notificar_seccion("costos", "no_disponible")

    # 7. propuesta
    _guardar_sec(
        "propuesta",
        "lista",
        {
            "ajustes": variante["ajustes"],
            "razonamiento": resultado_ia.get("razonamiento", []),
            "riesgos": resultado_ia.get("riesgos_propuesta", []),
            "veredicto": resultado_ia.get("veredicto"),
            "objeciones": resultado_ia.get("objeciones", []),
            "recortes": resultado_ia.get("recortes", []),
        },
        ("estratega", "riesgo", "estratega_revision"),
        q=int(quitadas.get("ajustes", 0))
        + int(quitadas.get("razonamiento", 0))
        + int(quitadas.get("riesgos_propuesta", 0))
        + int(quitadas.get("objeciones", 0)),
    )

    sesion.guardar(corrida_id)
    visibles = repo.leer_analisis(corrida_id, version)["secciones"]
    fallidas = [s for s in visibles if s["estado"] == "fallida"]
    estado_final = "completo" if not fallidas else "parcial"
    costo_total = str(Decimal(str(resultado_ia["costo"])))
    repo.cerrar_analisis(analisis_id, estado_final, costo_total)
    return repo.leer_analisis(corrida_id, version)


def reintentar_seccion(
    repo: Any,
    corrida_id: int,
    version: int,
    seccion: str,
    datos: dict,
    perfil: dict,
    pasarela: Any,
    *,
    avisar: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Reintenta una sección de un análisis `parcial` creando un intento nuevo (`16` D-19)."""
    actual = repo.leer_analisis(corrida_id, version)
    if not actual:
        raise ValueError("Análisis inexistente.")
    analisis_id = actual["id"]
    prov_id = getattr(pasarela, "proveedor_id", None) or actual.get("proveedor") or perfil["ia"]["proveedor"]
    parametros = agentes.ajustes_ia(perfil["ia"], prov_id)
    sesion = agentes.Sesion(pasarela, parametros, repo=repo, log=lambda _: None)

    if seccion == "planes" and datos.get("planes"):
        parrafos = agentes.explicar_planes(datos["planes"], sesion, log=lambda _: None)
        repo.registrar_seccion_ia(
            analisis_id,
            "planes",
            "lista",
            contenido={"parrafos": parrafos},
            proveedor=prov_id,
            modelo=parametros["modelo"],
            costo_usd=str(Decimal(str(sesion.costo()))),
        )
    else:
        disponibles = agentes.marcas(datos)
        contexto = f"Fecha: {datos['fecha']}\n\nDatos disponibles:\n{agentes._bloque_datos(disponibles)}"
        texto = sesion.pedir(
            "redactor",
            "Eres el redactor. Escribe el informe del mes: resumen, Argentina, mundo, por qué y qué vigilar.",
            contexto,
            "redactar",
        )
        contenido_por_sec = {
            "resumen": {
                "resumen": [agentes.completar(x, disponibles)[0] for x in texto.get("resumen", [])],
                "por_que": [agentes.completar(x, disponibles)[0] for x in texto.get("por_que", [])],
            },
            "argentina": {
                "mes": agentes.completar(texto.get("argentina_mes", ""), disponibles)[0],
                "anio": agentes.completar(texto.get("argentina_anio", ""), disponibles)[0],
            },
            "mundo": {
                "mes": agentes.completar(texto.get("mundo_mes", ""), disponibles)[0],
                "anio": agentes.completar(texto.get("mundo_anio", ""), disponibles)[0],
            },
            "que_vigilar": {
                "que_vigilar": [agentes.completar(x, disponibles)[0] for x in texto.get("que_vigilar", [])],
            },
        }
        if seccion not in contenido_por_sec:
            raise ValueError(f"La sección '{seccion}' requiere regenerar todo el análisis.")
        repo.registrar_seccion_ia(
            analisis_id,
            seccion,
            "lista",
            contenido=contenido_por_sec[seccion],
            proveedor=prov_id,
            modelo=parametros["modelo"],
            costo_usd=str(Decimal(str(sesion.costo()))),
        )

    if avisar is not None:
        avisar(
            tipo="seccion_lista",
            paso=f"seccion:{seccion}",
            datos={"seccion": seccion, "version": version, "estado": "lista"},
        )
    actualizado = repo.leer_analisis(corrida_id, version)
    if actual["estado"] == "parcial" and not any(s["estado"] == "fallida" for s in actualizado["secciones"]):
        repo.cerrar_analisis(analisis_id, "completo", actualizado.get("costo_usd"))
        actualizado = repo.leer_analisis(corrida_id, version)
    return actualizado
