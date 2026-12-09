"""Consultas y escrituras SQLite sobre series, fotos, corridas, aportes, IA y planes."""

import json

from inversor.nucleo.errores import CorridaYaAprobada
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


def _armar_corrida(fila):
    if not fila or not fila[0]:
        return None
    try:
        estado = json.loads(fila[0])
    except (ValueError, TypeError):
        return None
    if not isinstance(estado, dict) or not estado:
        return None
    if fila[1] is not None and "corrida" not in estado:
        estado["corrida"] = fila[1]
    if fila[2] and "fecha" not in estado:
        estado["fecha"] = fila[2]
    if fila[3] and "estado" not in estado:
        estado["estado"] = fila[3]
    estado["aprobada"] = fila[4]
    return estado


def ultima_corrida(base):
    fila = base.execute(
        """
        SELECT json, id, fecha, estado, aprobada
        FROM corridas
        WHERE json IS NOT NULL AND TRIM(json) NOT IN ('', '{}')
        ORDER BY id DESC
        LIMIT 1
        """
    ).fetchone()
    return _armar_corrida(fila)


def leer_corrida(base, corrida_id):
    fila = base.execute(
        "SELECT json, id, fecha, estado, aprobada FROM corridas WHERE id=?",
        (corrida_id,),
    ).fetchone()
    return _armar_corrida(fila)


def listar_corridas(base, antes_de=None, limite=50):
    if antes_de is not None:
        filas = base.execute(
            "SELECT id, fecha, estado, aprobada FROM corridas WHERE id < ? ORDER BY id DESC LIMIT ?",
            (antes_de, limite),
        ).fetchall()
    else:
        filas = base.execute(
            "SELECT id, fecha, estado, aprobada FROM corridas ORDER BY id DESC LIMIT ?",
            (limite,),
        ).fetchall()
    return [{"id": f[0], "fecha": f[1], "estado": f[2], "aprobada": f[3]} for f in filas]


def aprobar(base, corrida):
    fila = base.execute("SELECT aprobada FROM corridas WHERE id=?", (corrida,)).fetchone()
    if fila is None:
        return False
    if fila[0] is not None:
        raise CorridaYaAprobada(f"La corrida {corrida} ya fue aprobada.")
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
        "INSERT INTO llamadas_ia (corrida_id, rol, respuesta, tokens_entrada, tokens_salida, costo_usd) "
        "VALUES (?,?,?,?,?,?)",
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
    if corrida is not None:
        fila = base.execute(
            "SELECT json, corrida_id FROM paquetes_plan WHERE corrida_id=? ORDER BY id DESC LIMIT 1",
            (corrida,),
        ).fetchone()
    else:
        fila = base.execute("SELECT json, corrida_id FROM paquetes_plan ORDER BY id DESC LIMIT 1").fetchone()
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
            "SELECT ticker, clase, peso, precio, moneda, ccl FROM plan_posiciones WHERE plan_id=? ORDER BY ticker",
            (plan_id,),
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


def ultima_fecha_serie(base, serie):
    fila = base.execute("SELECT MAX(fecha) FROM series WHERE serie=?", (serie,)).fetchone()
    return a_fecha(fila[0]) if fila and fila[0] else None


def leer_cache(base, clave):
    fila = base.execute(
        "SELECT clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo, bytes "
        "FROM respuestas_fuente WHERE clave=?",
        (clave,),
    ).fetchone()
    if not fila:
        return None
    columnas = ("clave", "fuente", "url", "obtenido", "estado_http", "etag", "ultima_modificacion", "cuerpo", "bytes")
    return dict(zip(columnas, fila))


def guardar_cache(base, clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo):
    with base:
        base.execute(
            "INSERT OR REPLACE INTO respuestas_fuente "
            "(clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo, bytes) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo, len(cuerpo)),
        )


def registrar_salud_fuente(base, fuente, ok, desde_copia, antiguedad_dias, duracion_ms, detalle, momento=None):
    with base:
        base.execute(
            "INSERT INTO salud_fuentes "
            "(momento, fuente, ok, desde_copia, antiguedad_dias, duracion_ms, detalle) "
            "VALUES (?,?,?,?,?,?,?)",
            (momento or ahora(), fuente, int(bool(ok)), int(bool(desde_copia)), antiguedad_dias, duracion_ms, detalle),
        )


def salud_fuentes_reciente(base, limite=100):
    columnas = ("id", "momento", "fuente", "ok", "desde_copia", "antiguedad_dias", "duracion_ms", "detalle")
    filas = base.execute(
        "SELECT id, momento, fuente, ok, desde_copia, antiguedad_dias, duracion_ms, detalle "
        "FROM salud_fuentes ORDER BY id DESC LIMIT ?",
        (limite,),
    ).fetchall()
    return [dict(zip(columnas, f)) for f in filas]


def ultima_relectura_completa(base):
    fila = base.execute("SELECT MAX(momento) FROM salud_fuentes WHERE fuente='relectura_completa' AND ok=1").fetchone()
    return a_fecha(fila[0]) if fila and fila[0] else None


def guardar_feriados(base, filas, fuente):
    with base:
        base.executemany(
            "INSERT OR REPLACE INTO feriados (fecha, motivo, fuente) VALUES (?,?,?)",
            [(fecha, motivo, fuente) for fecha, motivo in filas],
        )


def leer_feriados(base, anio=None):
    if anio is None:
        filas = base.execute("SELECT fecha FROM feriados").fetchall()
    else:
        prefijo = f"{int(anio):04d}-%"
        filas = base.execute("SELECT fecha FROM feriados WHERE fecha LIKE ?", (prefijo,)).fetchall()
    return frozenset(a_fecha(f[0]) for f in filas)


def registrar_prueba_regla(base, fila):
    with base:
        base.execute(
            "INSERT INTO pruebas_reglas (momento, corrida_id, regla, parametros_json, huella_regla, "
            "ventanas_ganadas_pct, cond_ventanas, p_valor, p_valor_holm, cond_confianza, caida_regla_pct, "
            "caida_referencia_pct, cond_riesgo, exceso_primera_mitad, exceso_segunda_mitad, cond_estabilidad, "
            "aprueba, semilla, version_motor) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                fila.get("momento") or ahora(),
                fila.get("corrida_id"),
                fila["regla"],
                fila["parametros_json"],
                fila["huella_regla"],
                fila.get("ventanas_ganadas_pct"),
                int(bool(fila["cond_ventanas"])),
                fila.get("p_valor"),
                fila.get("p_valor_holm"),
                int(bool(fila["cond_confianza"])),
                fila.get("caida_regla_pct"),
                fila.get("caida_referencia_pct"),
                int(bool(fila["cond_riesgo"])),
                fila.get("exceso_primera_mitad"),
                fila.get("exceso_segunda_mitad"),
                int(bool(fila["cond_estabilidad"])),
                int(bool(fila["aprueba"])),
                int(fila.get("semilla", 7)),
                str(fila.get("version_motor", "3.0")),
            ),
        )


def huellas_reglas_probadas(base):
    filas = base.execute("SELECT DISTINCT huella_regla FROM pruebas_reglas").fetchall()
    return {f[0] for f in filas}


def listar_pruebas_reglas(base, limite=200):
    cols = (
        "id",
        "momento",
        "corrida_id",
        "regla",
        "parametros_json",
        "huella_regla",
        "ventanas_ganadas_pct",
        "cond_ventanas",
        "p_valor",
        "p_valor_holm",
        "cond_confianza",
        "caida_regla_pct",
        "caida_referencia_pct",
        "cond_riesgo",
        "exceso_primera_mitad",
        "exceso_segunda_mitad",
        "cond_estabilidad",
        "aprueba",
        "semilla",
        "version_motor",
    )
    filas = base.execute(
        "SELECT id, momento, corrida_id, regla, parametros_json, huella_regla, "
        "ventanas_ganadas_pct, cond_ventanas, p_valor, p_valor_holm, cond_confianza, caida_regla_pct, "
        "caida_referencia_pct, cond_riesgo, exceso_primera_mitad, exceso_segunda_mitad, cond_estabilidad, "
        "aprueba, semilla, version_motor FROM pruebas_reglas ORDER BY id DESC LIMIT ?",
        (limite,),
    ).fetchall()
    return [dict(zip(cols, f)) for f in filas]
