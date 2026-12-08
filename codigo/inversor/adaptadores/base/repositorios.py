"""Consultas y escrituras SQLite sobre series, fotos, corridas, aportes, IA y planes."""

import json

from inversor.nucleo.fechas import a_fecha, hoy

from .migraciones import ahora


def guardar_serie(base, serie, puntos, fuente, reemplazar=True):
    """`reemplazar`: las series ajustadas (Yahoo) cambian hacia atrás y se reescriben enteras."""
    momento = ahora()
    with base:
        if reemplazar:
            base.execute("DELETE FROM series WHERE serie=?", (serie,))
        base.executemany(
            "INSERT OR REPLACE INTO series VALUES (?,?,?,?,?)",
            [(serie, d.isoformat(), v, fuente, momento) for d, v in puntos],
        )


def leer_serie(base, serie, desde=None, hasta=None):
    sql, args = "SELECT fecha, valor FROM series WHERE serie=?", [serie]
    if desde:
        sql += " AND fecha>=?"
        args.append(desde.isoformat())
    if hasta:
        sql += " AND fecha<=?"
        args.append(hasta.isoformat())
    return [(a_fecha(f), v) for f, v in base.execute(sql + " ORDER BY fecha", args)]


def guardar_foto(base, nombre, datos):
    with base:
        base.execute(
            "INSERT OR REPLACE INTO fotos VALUES (?,?,?,?)",
            (nombre, hoy().isoformat(), json.dumps(datos, ensure_ascii=False), ahora()),
        )


def leer_foto(base, nombre):
    """(datos, fecha) de la foto más reciente, o (None, None)."""
    fila = base.execute(
        "SELECT json, fecha FROM fotos WHERE nombre=? ORDER BY fecha DESC LIMIT 1", (nombre,)
    ).fetchone()
    return (json.loads(fila[0]), fila[1]) if fila else (None, None)


def fotos_anteriores(base, nombre, antes_de):
    for (texto,) in base.execute("SELECT json FROM fotos WHERE nombre=? AND fecha<?", (nombre, antes_de)):
        yield json.loads(texto)


def ultimas_fotos(base, nombre, cuantas):
    """Las fotos más recientes primero."""
    return [
        json.loads(texto)
        for (texto,) in base.execute(
            "SELECT json FROM fotos WHERE nombre=? ORDER BY fecha DESC LIMIT ?", (nombre, cuantas)
        )
    ]


def guardar_corrida(base, estado, filas):
    """`filas`: [(ticker, clase, peso 0..1, precio, moneda, ccl)]. Nunca pisa corridas anteriores."""
    cursor = base.execute(
        "INSERT INTO corridas (fecha, creado, estado, json) VALUES (?,?,?,?)",
        (estado["fecha"], ahora(), estado["estado"], "{}"),
    )
    corrida = cursor.lastrowid
    estado["corrida"] = corrida
    base.execute("UPDATE corridas SET json=? WHERE id=?", (json.dumps(estado, ensure_ascii=False), corrida))
    base.executemany(
        "INSERT INTO recomendaciones VALUES (?,?,?,?,?,?,?,?)", [(corrida, estado["fecha"], *f) for f in filas]
    )
    base.commit()
    return corrida


def ultima_corrida(base):
    fila = base.execute("SELECT json, aprobada FROM corridas ORDER BY id DESC LIMIT 1").fetchone()
    if not fila:
        return None
    estado = json.loads(fila[0])
    estado["aprobada"] = fila[1]
    return estado


def aprobar(base, corrida):
    cambiadas = base.execute("UPDATE corridas SET aprobada=? WHERE id=?", (ahora(), corrida)).rowcount
    base.commit()
    return cambiadas == 1


def recomendaciones_por_mes(base, antes_de=None):
    """Última corrida de cada mes: {mes: [dict]}; opcionalmente solo meses anteriores a `antes_de`."""
    ids = base.execute("SELECT substr(fecha,1,7), MAX(id) FROM corridas GROUP BY 1 ORDER BY 1").fetchall()
    salida = {}
    for mes, corrida in ids:
        if antes_de and mes >= antes_de:
            continue
        salida[mes] = [
            dict(zip(("fecha", "ticker", "clase", "peso", "precio", "moneda", "ccl"), f))
            for f in base.execute(
                "SELECT fecha, ticker, clase, peso, precio, moneda, ccl FROM recomendaciones WHERE corrida_id=?",
                (corrida,),
            )
        ]
    return salida


def guardar_llamada_ia(base, corrida, rol, respuesta, entrada, salida, costo):
    base.execute(
        "INSERT INTO llamadas_ia VALUES (?,?,?,?,?,?)",
        (corrida, rol, json.dumps(respuesta, ensure_ascii=False), entrada, salida, costo),
    )
    base.commit()


def guardar_aporte(base, mes, monto):
    base.execute("INSERT INTO aportes (mes, monto_ars, creado) VALUES (?,?,?)", (mes, monto, ahora()))
    base.commit()


def aporte_del_mes(base, mes):
    """El último aporte cargado para el mes (AAAA-MM), o None."""
    fila = base.execute("SELECT monto_ars FROM aportes WHERE mes=? ORDER BY id DESC LIMIT 1", (mes,)).fetchone()
    return fila[0] if fila else None


def guardar_paquete(base, corrida, paquete):
    base.execute(
        "INSERT INTO paquetes_plan (corrida_id, huella, version_motor, json, creado) VALUES (?,?,?,?,?)",
        (corrida, paquete["huella"], paquete["version_motor"], json.dumps(paquete, ensure_ascii=False), ahora()),
    )
    base.commit()


def leer_paquete(base, corrida=None):
    """El paquete más reciente (de una corrida, si se indica), o None."""
    filtro, args = ("WHERE corrida_id=?", (corrida,)) if corrida is not None else ("", ())
    fila = base.execute(
        f"SELECT json, corrida_id FROM paquetes_plan {filtro} ORDER BY id DESC LIMIT 1", args
    ).fetchone()
    if not fila:
        return None
    return {"paquete": json.loads(fila[0]), "corrida": fila[1]}


def guardar_plan(base, corrida, plan, origen, posiciones):
    """`posiciones`: [(ticker, clase, peso 0..1, precio, moneda, ccl)]. Devuelve el id."""
    cursor = base.execute(
        "INSERT INTO planes (corrida_id, fecha, perfil_riesgo, horizonte_meses, monto_ars, origen, tope_cvar, "
        "huella, version_motor, estado, json, creado) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            corrida,
            plan["fecha"],
            plan["plan"],
            plan["horizonte"],
            plan["monto"],
            origen,
            (plan.get("tope") or {}).get("cvar"),
            plan["huella"],
            plan["version_motor"],
            plan["estado"],
            json.dumps(plan, ensure_ascii=False),
            ahora(),
        ),
    )
    base.executemany("INSERT INTO plan_posiciones VALUES (?,?,?,?,?,?,?)", [(cursor.lastrowid, *p) for p in posiciones])
    base.commit()
    return cursor.lastrowid


def existe_plan(base, huella, perfil_riesgo, horizonte, origen):
    return (
        base.execute(
            "SELECT 1 FROM planes WHERE huella=? AND perfil_riesgo=? AND horizonte_meses=? AND origen=?",
            (huella, perfil_riesgo, horizonte, origen),
        ).fetchone()
        is not None
    )


_COLUMNAS_PLAN = (
    "id",
    "corrida",
    "fecha",
    "plan",
    "horizonte",
    "monto",
    "origen",
    "tope",
    "estado",
    "creado",
    "cerrado",
    "resultado_usd",
    "dentro_del_rango",
    "supero_var",
)
_SELECT_PLAN = (
    "SELECT p.id, p.corrida_id, p.fecha, p.perfil_riesgo, p.horizonte_meses, p.monto_ars, p.origen, "
    "p.tope_cvar, p.estado, p.creado, r.fecha_cierre, r.resultado_usd, r.dentro_del_rango, "
    "r.supero_var FROM planes p LEFT JOIN plan_resultados r ON r.plan_id = p.id"
)


def listar_planes(base, limite=200):
    return [dict(zip(_COLUMNAS_PLAN, f)) for f in base.execute(f"{_SELECT_PLAN} ORDER BY p.id DESC LIMIT ?", (limite,))]


def leer_plan(base, plan_id):
    fila = base.execute("SELECT json FROM planes WHERE id=?", (plan_id,)).fetchone()
    if not fila:
        return None
    resumen = dict(zip(_COLUMNAS_PLAN, base.execute(f"{_SELECT_PLAN} WHERE p.id=?", (plan_id,)).fetchone()))
    return {
        **json.loads(fila[0]),
        **{k: resumen[k] for k in ("id", "corrida", "origen", "creado", "cerrado", "resultado_usd")},
    }


def planes_abiertos(base):
    """[{id, plan}] de los planes con reparto que todavía no tienen resultado."""
    filas = base.execute(
        "SELECT p.id, p.json FROM planes p LEFT JOIN plan_resultados r ON r.plan_id=p.id "
        "WHERE r.plan_id IS NULL AND p.estado!='sin_plan' ORDER BY p.id"
    )
    return [{"id": i, "plan": json.loads(texto)} for i, texto in filas.fetchall()]


def posiciones_de_plan(base, plan_id):
    columnas = ("ticker", "clase", "peso", "precio", "moneda", "ccl")
    return [
        dict(zip(columnas, f))
        for f in base.execute(
            f"SELECT {', '.join(columnas)} FROM plan_posiciones WHERE plan_id=? ORDER BY ticker", (plan_id,)
        )
    ]


_COLUMNAS_RESULTADO = (
    "fecha_cierre",
    "resultado_usd",
    "esperado_usd",
    "p10",
    "p90",
    "var",
    "dentro_del_rango",
    "supero_var",
)


def guardar_resultado_plan(base, plan_id, resultado):
    """Un plan se cierra una sola vez: si ya tiene resultado, no se toca."""
    with base:
        base.execute(
            "INSERT OR IGNORE INTO plan_resultados (plan_id, fecha_cierre, resultado_usd, esperado_usd, "
            "p10, p90, var, dentro_del_rango, supero_var, creado) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (plan_id, *(resultado[c] for c in _COLUMNAS_RESULTADO), ahora()),
        )


def resultados_de_planes(base):
    columnas = ("plan", "horizonte", "fecha", "origen", *_COLUMNAS_RESULTADO)
    return [
        dict(zip(columnas, f))
        for f in base.execute(
            "SELECT p.perfil_riesgo, p.horizonte_meses, p.fecha, p.origen, r.fecha_cierre, r.resultado_usd, "
            "r.esperado_usd, r.p10, r.p90, r.var, r.dentro_del_rango, r.supero_var "
            "FROM plan_resultados r JOIN planes p ON p.id=r.plan_id ORDER BY p.id"
        )
    ]


def guardar_validacion(base, validacion):
    texto, momento = json.dumps(validacion, ensure_ascii=False), ahora()
    base.executemany(
        "INSERT INTO validaciones_plan (fecha, version_motor, horizonte, perfil_riesgo, json, creado) "
        "VALUES (?,?,?,?,?,?)",
        [
            (validacion["fecha"], validacion["version_motor"], r["horizonte"], r["perfil"], texto, momento)
            for r in validacion["resultados"]
        ],
    )
    base.commit()


def ultima_validacion(base):
    fila = base.execute("SELECT json FROM validaciones_plan ORDER BY id DESC LIMIT 1").fetchone()
    return json.loads(fila[0]) if fila else None
