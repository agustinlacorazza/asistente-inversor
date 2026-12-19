"""Casos de uso de planes a 3 y 6 meses, validación histórica y seguimiento."""

from inversor.aplicacion import mercado
from inversor.config.carga import config, planes_config
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.validacion import validar_perfil
from inversor.dominio.planes.armado import generar
from inversor.dominio.planes.calculo import AVISO, MESES_LARGO, calcular, seguimiento_de
from inversor.dominio.planes.decision import plan_y_horizonte
from inversor.dominio.planes.historia import Historia
from inversor.dominio.planes.inflacion_eeuu import con_inflacion_eeuu
from inversor.dominio.planes.mercado import Dia
from inversor.dominio.planes.seguimiento import (
    MercadoSeguimiento,
    acierto_desde_resultados,
    avisos_desde_disparadores,
    disparadores_desde_datos,
    evaluar_vencidos,
)
from inversor.dominio.planes.validacion import correr_desde_historia, parametros
from inversor.dominio.reglas.backtest import SECTORES, pesos_base
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion
from inversor.nucleo.fechas import a_fecha
from inversor.nucleo.fechas import hoy as hoy_actual
from inversor.nucleo.formato import num, pct

DIAS_DE_VIGENCIA = 90
PLANES = ("largo", "moderado", "alto")


class PlanInvalido(ValueError):
    def __init__(self, mensaje, infracciones=()):
        super().__init__(mensaje)
        self.infracciones = list(infracciones)


def _perfil(perfil=None):
    perfil = perfil or cargar_perfil()
    archivo_perfil = "perfil_usuario.json" if (rutas.DATOS / "perfil_usuario.json").is_file() else "perfil.json"
    errores = validar_perfil(perfil, archivo=archivo_perfil)
    if errores:
        raise ErrorConfiguracion("Tu perfil tiene errores: " + " ".join(errores))
    return perfil


def planes_config_efectiva(repo, hoy=None):
    """`planes.json` con la inflación de EE. UU. completada desde el IPC bajado (si no hay valor cargado).

    Devuelve `(cfg, aviso)`; el aviso es de dato viejo y puede ser `None`."""
    hoy = hoy or hoy_actual()
    return con_inflacion_eeuu(planes_config(), repo.leer_serie("macro:cpi_eeuu"), hoy=hoy)


def _dia(repo, perfil, cfg, hoy=None):
    hoy = hoy or hoy_actual()
    universo = config("universo")
    datos_bonos = config("bonos")
    liq = liquidacion(hoy, datos_bonos["feriados_fijos"])
    analizados_bonos = mercado.bonos(repo, liq, hoy=hoy)[0]
    datos_pesos = mercado.pesos(repo, hoy=hoy)
    paneles = {n: repo.leer_foto(n)[0] or {} for n in ("arg_cedears", "arg_stocks", "arg_bonds", "arg_notes")}
    return Dia(
        perfil=perfil,
        cfg=cfg,
        hoy=hoy,
        universo=universo,
        datos_bonos=datos_bonos,
        bonos=analizados_bonos,
        pesos=datos_pesos,
        paneles=paneles,
        leer_serie=lambda nombre: repo.leer_serie(nombre, hasta=hoy),
        ultimas_fotos=repo.ultimas_fotos,
        banda_serie=repo.leer_serie("bcra:banda_superior"),
        catalogo_comisiones=config("comisiones"),
    )


def _mercado_seguimiento(repo, cfg=None):
    return MercadoSeguimiento(
        repo.leer_serie,
        config("universo"),
        config("bonos"),
        cfg or planes_config_efectiva(repo)[0],
    )


def cerrar_vencidos(repo, hoy=None):
    """Guarda el resultado de los planes cuyo plazo ya pasó. Cada plan se cierra una sola vez."""
    hoy = hoy or hoy_actual()
    m = _mercado_seguimiento(repo)
    abiertos = [(r, repo.posiciones_de_plan(r["id"])) for r in repo.planes_abiertos()]
    cierres = evaluar_vencidos(abiertos, m, hoy)
    for plan_id, resultado in cierres:
        repo.guardar_resultado_plan(plan_id, resultado)
    return len(cierres)


def disparadores_planes(repo, hoy=None):
    hoy = hoy or hoy_actual()
    m = _mercado_seguimiento(repo)
    abiertos = [(r, repo.posiciones_de_plan(r["id"])) for r in repo.planes_abiertos()]
    vigente = repo.ultima_validacion()
    return disparadores_desde_datos(abiertos, m, vigente, hoy)


def avisos_planes(repo, hoy=None):
    return avisos_desde_disparadores(disparadores_planes(repo, hoy=hoy))


def validacion_vigente(repo, perfil, cfg, hoy=None):
    """(validación para usar, ¿hay que repetirla?). Si cambió un parámetro, la guardada ya no vale."""
    hoy = hoy or hoy_actual()
    guardada = repo.ultima_validacion()
    if not guardada or guardada["parametros"] != parametros(perfil, cfg):
        return {"estado": "sin_validar"}, True
    vieja = (hoy - a_fecha(guardada["fecha"])).days > DIAS_DE_VIGENCIA
    return guardada, vieja


def validar_ahora(repo, perfil=None, cfg=None, log=print, hoy=None):
    hoy = hoy or hoy_actual()
    perfil = _perfil(perfil)
    cfg = cfg or planes_config_efectiva(repo, hoy)[0]
    universo = config("universo")
    datos_bonos = config("bonos")
    liq = liquidacion(hoy, datos_bonos["feriados_fijos"])
    analizados_bonos = mercado.bonos(repo, liq, hoy=hoy)[0]
    historia = Historia(perfil, cfg, hoy, universo, datos_bonos, analizados_bonos, repo.leer_serie)
    pesos = pesos_base(perfil)
    series_reglas = {t: repo.leer_serie(f"px:{t}", hasta=hoy) for t in set(pesos) | set(SECTORES) | {"SPY"}}
    efectivo = repo.leer_serie("px:^IRX")
    resultado = correr_desde_historia(historia, series_reglas, efectivo, hoy, perfil, cfg, log=log)
    repo.guardar_validacion(resultado)
    return resultado


def preparar(repo, perfil=None, largo_filas=None, monto=None, validar=False, log=print, hoy=None):
    """{"paquete", "planes", "validacion"} con los datos guardados. No escribe los planes."""
    hoy = hoy or hoy_actual()
    perfil = _perfil(perfil)
    cfg, aviso_eeuu = planes_config_efectiva(repo, hoy)
    vigente, repetir = validacion_vigente(repo, perfil, cfg, hoy=hoy)
    aviso = None
    if validar and repetir:
        log("Probando los planes contra la historia (un par de minutos; se repite cada 3 meses)…")
        try:
            vigente = validar_ahora(repo, perfil, cfg, log, hoy=hoy)
        except Exception as e:
            aviso = f"No se pudo hacer la prueba histórica de los planes: {e}"
    if monto is None:
        monto = repo.aporte_del_mes(hoy.isoformat()[:7])
    dia = _dia(repo, perfil, cfg, hoy=hoy)
    resultado = generar(dia, perfil, cfg, largo_filas, monto, vigente)
    resultado["validacion"] = vigente
    for texto in (aviso, aviso_eeuu):
        if texto:
            for p in resultado["planes"]:
                p["avisos"].append(texto)
    return resultado


def _posiciones(paquete, posiciones):
    """Filas para seguir el plan después: precio de hoy en la moneda en que se medirá."""
    salida = []
    for p in posiciones:
        s = paquete["seguimiento"][p["ticker"]]
        salida.append((p["ticker"], p["clase"], p["peso"] / 100, s["precio"], s["moneda"], paquete["ccl"]))
    return salida


def persistir(repo, corrida, resultado):
    """Guarda el paquete y los cuatro planes del sistema. Volver a correr con lo mismo no los duplica."""
    paquete = resultado["paquete"]
    repo.guardar_paquete(corrida, paquete)
    if paquete["estado"] != "ok":
        return
    for p in resultado["planes"]:
        if not repo.existe_plan(p["huella"], p["plan"], p["horizonte"], "sistema"):
            repo.guardar_plan(corrida, p, "sistema", _posiciones(paquete, p["posiciones"]))


def generar_ahora(repo, log=print):
    """Planes con los datos guardados, sin la corrida mensual completa (botón del panel)."""
    corrida = repo.ultima_corrida()
    filas = ((corrida or {}).get("recomendacion") or {}).get("filas") or None
    log("Armando los planes a 3 y 6 meses…")
    cerrar_vencidos(repo)
    resultado = preparar(repo, largo_filas=filas, validar=True, log=log)
    persistir(repo, (corrida or {}).get("corrida"), resultado)
    return resultado


def guardar_ajuste(repo, pedido):
    """Recalcula en el servidor lo que pide el panel, lo valida y lo guarda."""
    corrida = pedido.get("corrida")
    registro = repo.leer_paquete(None if corrida is None else int(corrida))
    if not registro or registro["paquete"]["estado"] != "ok":
        raise ValueError("Primero genera los planes.")
    paquete = registro["paquete"]
    nombre, horizonte = pedido.get("plan"), pedido.get("horizonte")
    if nombre not in PLANES:
        raise ValueError("El plan es largo, moderado o alto.")
    horizonte = MESES_LARGO if nombre == "largo" else horizonte
    if not isinstance(horizonte, int) or str(horizonte) not in paquete["limites"][nombre]:
        raise ValueError("El horizonte es de 3 o 6 meses.")
    manual, tope, monto = pedido.get("manual"), pedido.get("tope"), pedido.get("monto")
    if manual is not None and not isinstance(manual, dict):
        raise ValueError("Ajuste a mano inválido.")
    if isinstance(monto, bool) or not isinstance(monto, (int, float)) or monto < 1:
        raise ValueError("El monto va entre 1 y 10.000 millones.")
    resultado = calcular(paquete, nombre, horizonte, monto, tope=tope, manual=manual)
    if resultado["estado"] != "ok":
        raise PlanInvalido(resultado["motivo"])
    if resultado["infracciones"]:
        raise PlanInvalido(" ".join(x["texto"] for x in resultado["infracciones"]), resultado["infracciones"])
    defecto = paquete["topes"][nombre][str(horizonte)]["defecto"]
    ajustado = manual is not None or (tope is not None and abs(tope - defecto) > 1e-9)
    h = str(horizonte)
    if resultado["posiciones"]:
        resultado.update(seguimiento_de(paquete, horizonte, resultado["posiciones"], resultado["metricas"]))
    resultado.update(
        fecha=paquete["fecha"],
        huella=paquete["huella"],
        version_motor=paquete["version_motor"],
        aviso=AVISO,
        referencias=paquete["referencias"][h],
        validacion=paquete["validacion"],
        elegido=True,
        r_pesos={
            p["ticker"]: paquete["r_pesos"][h][p["ticker"]]
            for p in resultado["posiciones"]
            if p["ticker"] in paquete["r_pesos"][h]
        },
        expectativas={p["ticker"]: paquete["expectativas"][h][p["ticker"]] for p in resultado["posiciones"]},
    )
    resultado["id"] = repo.guardar_plan(
        registro["corrida"],
        resultado,
        "ajuste" if ajustado else "usuario",
        _posiciones(paquete, resultado["posiciones"]),
    )
    repo.reemplazar_anteriores(resultado["id"])  # un plan seguido por plazo: el nuevo cierra al anterior
    return resultado


def seguir_aprobada(repo, corrida, entrada, resultado):
    """Una decisión aprobada en «Decidir hoy» pasa a ser el plan que se sigue: (plan guardado, motivo).

    Se guarda lo que se aprobó (el monto, el plazo y el reparto de esa pantalla) con la misma validación que
    «Seguir este plan»; el nuevo cierra al anterior del mismo plazo. Si no se puede (no hay planes para esa corrida,
    el reparto rompe un límite), no falla: devuelve `(None, motivo)` y la aprobación sigue valiendo. Un horizonte que
    no es una de las cinco claves (largo, moderado_3, moderado_6, alto_3, alto_6) no es un error: `(None, "")`.
    El plan que se sigue es el de la clave aprobada, con su plazo de 3, 6 o 12 meses."""
    clave = str(entrada.get("horizonte") or (entrada.get("objetivo") or {}).get("plan") or "largo")
    plan_y_plazo = plan_y_horizonte(clave)
    if plan_y_plazo is None:
        return None, ""
    plan, horizonte = plan_y_plazo
    if plan != "largo" and resultado.get("justificado") is False:
        return None, "El plan de este plazo no está justificado hoy (reparto de refugio): no se sigue como plan."
    try:
        monto = float(entrada.get("aporte_ars") or entrada.get("aporteArs") or entrada.get("aporte") or 0)
    except (TypeError, ValueError):
        monto = 0.0
    if monto < 1:
        return None, "No hay un aporte para seguir: el plan se sigue con el monto de la decisión."
    pesos = resultado.get("pesos_por_clase")
    if not isinstance(pesos, list) or len(pesos) != len(CLASES):
        return None, "No pudimos armar el reparto aprobado para seguirlo."
    manual = {c: float(w) for c, w in zip(CLASES, pesos, strict=True) if w}
    try:
        guardado = guardar_ajuste(
            repo, {"corrida": corrida, "plan": plan, "horizonte": horizonte, "monto": monto, "manual": manual}
        )
    except ValueError as error:  # PlanInvalido es un ValueError
        return None, str(error)
    return guardado, ""


def guardados(repo, hoy=None):
    """Los planes con sus motivos de revisión de hoy, y el acierto acumulado del sistema.

    Lista también los que el sistema guarda solo en cada corrida (`origen = 'sistema'`): sirven para medir cuánto
    acierta Inversor. La interfaz muestra como "tuyos" solo los de otro origen."""
    lista = repo.listar_planes()
    activos = disparadores_planes(repo, hoy=hoy)
    for p in lista:
        propios = [d for d in activos if d["plan_id"] == p["id"]]
        p["disparadores"] = [d["texto"] for d in propios]
        p["elegido"] = any(d["elegido"] for d in propios)
    return {
        "planes": lista,
        "acierto": acierto_desde_resultados(repo.resultados_de_planes()),
        "avisos": avisos_desde_disparadores(activos),
    }


def _resumen_validacion(v):
    return {
        "estado": v["estado"],
        "fecha": v.get("fecha"),
        "reglas": v.get("reglas", {}),
        "notas": v.get("notas", []),
        "resultados": [{k: x for k, x in r.items() if k != "avisos"} for r in v.get("resultados", [])],
    }


def para_informe(resultado):
    """Lo que se guarda dentro de la corrida (el paquete completo va aparte)."""
    paquete = resultado["paquete"]
    salida = []
    for p in resultado["planes"]:
        m = p["metricas"] or {}
        salida.append(
            {
                "perfil": p["perfil"],
                "horizonte": p["horizonte"],
                "estado": p["estado"],
                "motivo": p["motivo"],
                "clases": p["clases"],
                "tope": (p.get("tope") or {}).get("cvar"),
                "posiciones": [{"ticker": x["ticker"], "peso": x["peso"]} for x in p["posiciones"]],
                **{k: m.get(k) for k in ("esperado", "p10", "p90", "cvar", "prob_perdida")},
            }
        )
    avisos = []
    for p in resultado["planes"]:
        avisos += [a for a in p["avisos"] if a not in avisos]
    return {
        "aviso": AVISO,
        "fecha": paquete["fecha"],
        "huella": paquete["huella"],
        "planes": salida,
        "avisos": avisos,
        "validacion": _resumen_validacion(resultado["validacion"]),
    }


def texto_plan(p):
    """Un plan para la terminal."""
    lineas = [f"Plan {p['perfil']} a {p['horizonte']} meses ({p['estado']})", AVISO]
    if not p["metricas"]:
        return "\n".join(lineas + [p["motivo"]])
    m = p["metricas"]
    real = p.get("real") or {}
    # El tope vive en el mundo en que se eligió el plan: pesos reales si hay inflación histórica.
    peor = real["cvar"] if "cvar" in real else m["cvar"]
    lineas += [
        f"Monto: ${num(p['monto'])}",
        f"Esperado {pct(m['esperado'], signo=True)} en dólares; rango {pct(m['p10'], signo=True)} a "
        f"{pct(m['p90'], signo=True)}; probabilidad de perder {pct(m['prob_perdida'], 0)}",
    ]
    if "cvar" in real:
        lineas.append(
            f"Contra la inflación, en pesos: {pct(real['esperado'], signo=True)}; probabilidad de quedar "
            f"por debajo de la inflación {pct(real['prob_perder'], 0)}"
        )
    lineas += [f"Peor 5%: -{pct(max(peor, 0))} (tope -{pct(p['tope']['cvar'])}, {p['tope']['referencia']})", ""]
    compras = {c["ticker"]: c for c in p["compras"]}
    for x in p["posiciones"]:
        c = compras[x["ticker"]]
        cantidad = "" if c["cantidad"] is None else f"{num(c['cantidad'])} u."
        lineas.append(f"  {x['ticker']:<10} {x['peso']:5.1f}%  ${num(c['monto']):>12}  {cantidad}")
    lineas += ["", *[f"! {a}" for a in p["avisos"]]]
    return "\n".join(lineas)


def tabla_validacion(v):
    """La prueba histórica para la terminal."""
    lineas = [
        f"Prueba histórica del {v['fecha']}: {v['estado']}",
        "",
        f"{'Plan':<10}{'Plazo':>6}{'Decis.':>8}{'Indep.':>8}{'Excesos':>9}{'Factor':>8}{'Rango':>8}"
        f"{'Gana':>7}{'Medio':>8}{'Ref.':>8}{'Caída':>8}{'Ref.':>8}",
    ]
    for r in v["resultados"]:
        if "independientes" not in r:
            lineas.append(f"{r['perfil']:<10}{r['horizonte']:>6}  sin historia suficiente")
            continue
        lineas.append(
            f"{r['perfil']:<10}{r['horizonte']:>6}{r['decisiones']:>8}{r['independientes']:>8}"
            f"{r['excesos_var']:>9}{num(r['factor'], 1):>8}{pct(r['cobertura'], 0):>8}{pct(r['ganadas'], 0):>7}"
            f"{pct(r['medio']):>8}{pct(r['medio_referencia']):>8}{pct(r['caida']):>8}"
            f"{pct(r['caida_referencia']):>8}"
        )
    for meses, reglas in v["reglas"].items():
        for nombre, r in reglas.items():
            gano = "s/d" if r["ventanas_ganadas"] is None else pct(r["ventanas_ganadas"], 0)
            lineas.append(
                f"Regla {nombre} a {meses} meses: {'aprobada' if r['aprobada'] else 'no aprobada'} "
                f"(ganó {gano} de las ventanas)"
            )
    return "\n".join(lineas + ["", *v["notas"]])
