"""Los planes ya calculados: validación vigente, guardado, ajustes del usuario e informe.

El servidor es la fuente de verdad: lo que se guarda se recalcula acá desde el paquete guardado, nunca con
números que mande el navegador.
"""

from . import comun, db, planes, planes_config, seguimiento_planes, validacion
from .comun import num, pct
from .perfil import validar as validar_perfil

DIAS_DE_VIGENCIA = 90
PLANES = ("largo", "moderado", "alto")


class PlanInvalido(ValueError):
    def __init__(self, mensaje, infracciones=()):
        super().__init__(mensaje)
        self.infracciones = list(infracciones)


def _perfil(perfil=None):
    perfil = perfil or comun.perfil()
    errores = validar_perfil(perfil)
    if errores:
        raise ValueError("Tu perfil tiene errores: " + " ".join(errores))
    return perfil


def validacion_vigente(base, perfil, cfg):
    """(validación para usar, ¿hay que repetirla?). Si cambió un parámetro, la guardada ya no vale."""
    guardada = db.ultima_validacion(base)
    if not guardada or guardada["parametros"] != validacion.parametros(perfil, cfg):
        return {"estado": "sin_validar"}, True
    vieja = (comun.hoy() - comun.a_fecha(guardada["fecha"])).days > DIAS_DE_VIGENCIA
    return guardada, vieja


def validar_ahora(base, perfil=None, cfg=None, log=print):
    perfil, cfg = _perfil(perfil), cfg or planes_config.cargar()
    resultado = validacion.correr(base, perfil, cfg, log)
    db.guardar_validacion(base, resultado)
    return resultado


def preparar(base, perfil=None, largo_filas=None, monto=None, validar=False, log=print):
    """{"paquete", "planes", "validacion"} con los datos guardados. No escribe los planes."""
    perfil, cfg = _perfil(perfil), planes_config.cargar()
    vigente, repetir = validacion_vigente(base, perfil, cfg)
    aviso = None
    if validar and repetir:
        log("Probando los planes contra la historia (un par de minutos; se repite cada 3 meses)…")
        try:
            vigente = validar_ahora(base, perfil, cfg, log)
        except Exception as e:  # sin prueba igual hay planes, y lo dicen
            aviso = f"No se pudo hacer la prueba histórica de los planes: {e}"
    if monto is None:
        monto = db.aporte_del_mes(base, comun.hoy().isoformat()[:7])
    resultado = planes.generar(base, perfil, cfg, largo_filas, monto, vigente)
    resultado["validacion"] = vigente
    if aviso:
        for p in resultado["planes"]:
            p["avisos"].append(aviso)
    return resultado


def _posiciones(paquete, posiciones):
    """Filas para seguir el plan después: precio de hoy en la moneda en que se medirá."""
    salida = []
    for p in posiciones:
        s = paquete["seguimiento"][p["ticker"]]
        salida.append((p["ticker"], p["clase"], p["peso"] / 100, s["precio"], s["moneda"], paquete["ccl"]))
    return salida


def persistir(base, corrida, resultado):
    """Guarda el paquete y los cuatro planes del sistema. Volver a correr con lo mismo no los duplica."""
    paquete = resultado["paquete"]
    db.guardar_paquete(base, corrida, paquete)
    if paquete["estado"] != "ok":
        return
    for p in resultado["planes"]:
        if not db.existe_plan(base, p["huella"], p["plan"], p["horizonte"], "sistema"):
            db.guardar_plan(base, corrida, p, "sistema", _posiciones(paquete, p["posiciones"]))


def generar_ahora(base, log=print):
    """Planes con los datos guardados, sin la corrida mensual completa (botón del panel)."""
    corrida = db.ultima_corrida(base)
    filas = ((corrida or {}).get("recomendacion") or {}).get("filas") or None
    log("Armando los planes a 3 y 6 meses…")
    seguimiento_planes.cerrar_vencidos(base)
    resultado = preparar(base, largo_filas=filas, validar=True, log=log)
    persistir(base, (corrida or {}).get("corrida"), resultado)
    return resultado


def guardar_ajuste(base, pedido):
    """Recalcula en el servidor lo que pide el panel, lo valida y lo guarda."""
    corrida = pedido.get("corrida")
    registro = db.leer_paquete(base, None if corrida is None else int(corrida))
    if not registro or registro["paquete"]["estado"] != "ok":
        raise ValueError("Primero genera los planes.")
    paquete = registro["paquete"]
    nombre, horizonte = pedido.get("plan"), pedido.get("horizonte")
    if nombre not in PLANES:
        raise ValueError("El plan es largo, moderado o alto.")
    horizonte = planes.MESES_LARGO if nombre == "largo" else horizonte
    if not isinstance(horizonte, int) or str(horizonte) not in paquete["limites"][nombre]:
        raise ValueError("El horizonte es de 3 o 6 meses.")
    manual, tope, monto = pedido.get("manual"), pedido.get("tope"), pedido.get("monto")
    if manual is not None and not isinstance(manual, dict):
        raise ValueError("Ajuste a mano inválido.")
    if isinstance(monto, bool) or not isinstance(monto, (int, float)) or monto < 1:
        raise ValueError("El monto va entre 1 y 10.000 millones.")
    resultado = planes.calcular(paquete, nombre, horizonte, monto, tope=tope, manual=manual)
    if resultado["estado"] != "ok":
        raise PlanInvalido(resultado["motivo"])
    if resultado["infracciones"]:
        raise PlanInvalido(" ".join(x["texto"] for x in resultado["infracciones"]), resultado["infracciones"])
    defecto = paquete["topes"][nombre][str(horizonte)]["defecto"]
    ajustado = manual is not None or (tope is not None and abs(tope - defecto) > 1e-9)
    h = str(horizonte)
    if resultado["posiciones"]:
        resultado.update(planes.seguimiento_de(paquete, horizonte, resultado["posiciones"], resultado["metricas"]))
    resultado.update(
        fecha=paquete["fecha"],
        huella=paquete["huella"],
        version_motor=paquete["version_motor"],
        aviso=planes.AVISO,
        referencias=paquete["referencias"][h],
        validacion=paquete["validacion"],
        elegido=True,  # lo guardó el usuario: sus disparadores se avisan en el inicio
        r_pesos={
            p["ticker"]: paquete["r_pesos"][h][p["ticker"]]
            for p in resultado["posiciones"]
            if p["ticker"] in paquete["r_pesos"][h]
        },
        expectativas={p["ticker"]: paquete["expectativas"][h][p["ticker"]] for p in resultado["posiciones"]},
    )
    resultado["id"] = db.guardar_plan(
        base,
        registro["corrida"],
        resultado,
        "ajuste" if ajustado else "sistema",
        _posiciones(paquete, resultado["posiciones"]),
    )
    return resultado


def guardados(base):
    """Los planes con sus motivos de revisión de hoy, y el acierto acumulado del sistema."""
    lista, activos = db.listar_planes(base), seguimiento_planes.disparadores(base)
    for p in lista:
        propios = [d for d in activos if d["plan_id"] == p["id"]]
        p["disparadores"] = [d["texto"] for d in propios]
        p["elegido"] = any(d["elegido"] for d in propios)
    return {"planes": lista, "acierto": seguimiento_planes.acierto(base), "avisos": seguimiento_planes.avisos(base)}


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
        "aviso": planes.AVISO,
        "fecha": paquete["fecha"],
        "huella": paquete["huella"],
        "planes": salida,
        "avisos": avisos,
        "validacion": _resumen_validacion(resultado["validacion"]),
    }


def texto_plan(p):
    """Un plan para la terminal."""
    lineas = [f"Plan {p['perfil']} a {p['horizonte']} meses ({p['estado']})", planes.AVISO]
    if not p["metricas"]:
        return "\n".join(lineas + [p["motivo"]])
    m = p["metricas"]
    lineas += [
        f"Monto: ${num(p['monto'])}",
        f"Esperado {pct(m['esperado'], signo=True)} en dólares; rango {pct(m['p10'], signo=True)} a "
        f"{pct(m['p90'], signo=True)}; probabilidad de perder {pct(m['prob_perdida'], 0)}",
        f"Peor 5%: -{pct(max(m['cvar'], 0))} (tope -{pct(p['tope']['cvar'])}, {p['tope']['referencia']})",
        "",
    ]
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
