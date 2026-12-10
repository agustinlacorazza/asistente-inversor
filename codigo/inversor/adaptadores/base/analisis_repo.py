"""Repositorio SQLite de análisis con IA, secciones y elecciones de variante (`16` D-06, D-08, D-19)."""

from __future__ import annotations

import json

from .migraciones import ahora

SECCIONES_FIJAS = ("planes", "resumen", "argentina", "mundo", "que_vigilar", "costos", "propuesta", "vision")


def crear_analisis(
    base,
    corrida_id: int,
    *,
    trabajo_id: str | None = None,
    proveedor: str | None = None,
    modelo: str | None = None,
    reutilizado_de: int | None = None,
    estado: str = "en_curso",
    huella_foto: str | None = None,
    huella_config: str | None = None,
    huella_textos: str | None = None,
    analistas_de: int | None = None,
) -> dict:
    momento = ahora()
    with base:
        fila = base.execute(
            "SELECT COALESCE(MAX(version), 0) FROM analisis_ia WHERE corrida_id=?", (corrida_id,)
        ).fetchone()
        version = int(fila[0]) + 1
        cur = base.execute(
            "INSERT INTO analisis_ia "
            "(corrida_id, version, trabajo_id, proveedor, modelo, estado, creado, reutilizado_de, "
            "huella_foto, huella_config, huella_textos, analistas_de) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                corrida_id,
                version,
                trabajo_id,
                proveedor,
                modelo,
                estado,
                momento,
                reutilizado_de,
                huella_foto,
                huella_config,
                huella_textos,
                analistas_de,
            ),
        )
    return {
        "id": cur.lastrowid,
        "corrida_id": corrida_id,
        "version": version,
        "trabajo_id": trabajo_id,
        "proveedor": proveedor,
        "modelo": modelo,
        "estado": estado,
        "creado": momento,
        "terminado": None,
        "costo_usd": None,
        "reutilizado_de": reutilizado_de,
        "huella_foto": huella_foto,
        "huella_config": huella_config,
        "huella_textos": huella_textos,
        "analistas_de": analistas_de,
        "variante": None,
    }


def guardar_variante_analisis(base, analisis_id: int, variante: dict) -> None:
    with base:
        base.execute(
            "UPDATE analisis_ia SET variante_json=? WHERE id=?",
            (json.dumps(variante, ensure_ascii=False), analisis_id),
        )


def cerrar_analisis(base, analisis_id: int, estado: str, costo_usd: str | None = None) -> None:
    with base:
        base.execute(
            "UPDATE analisis_ia SET estado=?, terminado=?, costo_usd=? WHERE id=?",
            (estado, ahora(), costo_usd, analisis_id),
        )


def registrar_seccion(
    base,
    analisis_id: int,
    seccion: str,
    estado: str,
    *,
    contenido: dict | None = None,
    fuentes: dict[str, str] | None = None,
    proveedor: str | None = None,
    modelo: str | None = None,
    respaldo_de: str | None = None,
    motivo: str | None = None,
    duracion_ms: int | None = None,
    tokens_entrada: int | None = None,
    tokens_salida: int | None = None,
    costo_usd: str | None = None,
    quitadas: int = 0,
) -> dict:
    momento = ahora()
    contenido_json = json.dumps(contenido, ensure_ascii=False) if contenido is not None else None
    fuentes_json = json.dumps(fuentes or {}, ensure_ascii=False)
    with base:
        fila = base.execute(
            "SELECT COALESCE(MAX(intento), 0) FROM secciones_ia WHERE analisis_id=? AND seccion=?",
            (analisis_id, seccion),
        ).fetchone()
        intento = int(fila[0]) + 1
        cur = base.execute(
            "INSERT INTO secciones_ia (analisis_id, seccion, intento, estado, contenido_json, fuentes_json, "
            "proveedor, modelo, respaldo_de, motivo, duracion_ms, tokens_entrada, tokens_salida, costo_usd, "
            "quitadas, creado) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                analisis_id,
                seccion,
                intento,
                estado,
                contenido_json,
                fuentes_json,
                proveedor,
                modelo,
                respaldo_de,
                motivo,
                duracion_ms,
                tokens_entrada,
                tokens_salida,
                costo_usd,
                quitadas,
                momento,
            ),
        )
    return {
        "id": cur.lastrowid,
        "analisis_id": analisis_id,
        "seccion": seccion,
        "intento": intento,
        "estado": estado,
        "contenido": contenido,
        "fuentes": fuentes or {},
        "proveedor": proveedor,
        "modelo": modelo,
        "respaldo_de": respaldo_de,
        "motivo": motivo,
        "duracion_ms": duracion_ms,
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "costo_usd": costo_usd,
        "quitadas": quitadas,
        "creado": momento,
    }


def secciones_visibles(base, analisis_id: int) -> list[dict]:
    """Para cada sección fija, devuelve el último intento `lista` o, si no hay, el último intento (D-19)."""
    filas = base.execute(
        "SELECT seccion, intento, estado, contenido_json, fuentes_json, proveedor, modelo, respaldo_de, "
        "motivo, duracion_ms, tokens_entrada, tokens_salida, costo_usd, quitadas "
        "FROM secciones_ia WHERE analisis_id=? ORDER BY intento",
        (analisis_id,),
    ).fetchall()
    por_seccion: dict[str, list[dict]] = {s: [] for s in SECCIONES_FIJAS}
    for f in filas:
        por_seccion.setdefault(f[0], []).append(
            {
                "seccion": f[0],
                "intento": f[1],
                "estado": f[2],
                "contenido": json.loads(f[3]) if f[3] is not None else None,
                "fuentes": json.loads(f[4]) if f[4] else {},
                "proveedor": f[5],
                "modelo": f[6],
                "respaldo_de": f[7],
                "motivo": f[8],
                "duracion_ms": f[9],
                "tokens_entrada": f[10],
                "tokens_salida": f[11],
                "costo_usd": f[12],
                "quitadas": f[13],
            }
        )
    salida: list[dict] = []
    for sec in SECCIONES_FIJAS:
        intentos = por_seccion.get(sec, [])
        if not intentos:
            salida.append(
                {
                    "seccion": sec,
                    "intento": 0,
                    "estado": "pendiente",
                    "contenido": None,
                    "fuentes": {},
                    "proveedor": None,
                    "modelo": None,
                    "respaldo_de": None,
                    "motivo": None,
                    "duracion_ms": None,
                    "tokens_entrada": None,
                    "tokens_salida": None,
                    "costo_usd": None,
                    "quitadas": 0,
                }
            )
            continue
        listas = [x for x in intentos if x["estado"] == "lista"]
        salida.append(listas[-1] if listas else intentos[-1])
    return salida


def leer_analisis(base, corrida_id: int, version: int | None = None) -> dict | None:
    if version is None:
        fila = base.execute(
            "SELECT id, corrida_id, version, trabajo_id, proveedor, modelo, estado, creado, terminado, "
            "costo_usd, reutilizado_de, variante_json, huella_foto, huella_config, huella_textos, analistas_de "
            "FROM analisis_ia WHERE corrida_id=? ORDER BY version DESC LIMIT 1",
            (corrida_id,),
        ).fetchone()
    else:
        fila = base.execute(
            "SELECT id, corrida_id, version, trabajo_id, proveedor, modelo, estado, creado, terminado, "
            "costo_usd, reutilizado_de, variante_json, huella_foto, huella_config, huella_textos, analistas_de "
            "FROM analisis_ia WHERE corrida_id=? AND version=?",
            (corrida_id, version),
        ).fetchone()
    if not fila:
        return None
    secciones = secciones_visibles(base, fila[0])
    secciones_listas = sum(1 for s in secciones if s["estado"] == "lista")
    return {
        "id": fila[0],
        "corrida_id": fila[1],
        "version": fila[2],
        "trabajo_id": fila[3],
        "proveedor": fila[4],
        "modelo": fila[5],
        "estado": fila[6],
        "creado": fila[7],
        "terminado": fila[8],
        "costo_usd": fila[9],
        "reutilizado_de": fila[10],
        "variante": json.loads(fila[11]) if fila[11] is not None else None,
        "huella_foto": fila[12],
        "huella_config": fila[13],
        "huella_textos": fila[14],
        "analistas_de": fila[15],
        "secciones": secciones,
        "secciones_listas": secciones_listas,
        "secciones_total": 8,
    }


def buscar_analisis_por_huella(
    base,
    corrida_id: int,
    huella_foto: str,
    huella_config: str,
    huella_textos: str,
) -> dict | None:
    """Busca un análisis cerrado reutilizable con las mismas huellas (`14` §5.1.6)."""
    fila = base.execute(
        "SELECT version FROM analisis_ia "
        "WHERE corrida_id=? AND huella_foto=? AND huella_config=? AND huella_textos=? "
        "AND estado IN ('completo', 'reutilizado') "
        "ORDER BY id DESC LIMIT 1",
        (corrida_id, huella_foto, huella_config, huella_textos),
    ).fetchone()
    if not fila:
        return None
    return leer_analisis(base, corrida_id, int(fila[0]))


def guardar_resultado_analista(
    base,
    analisis_id: int,
    tarea: str,
    contenido: dict,
    fuentes: list[str] | dict[str, str],
) -> None:
    momento = ahora()
    with base:
        base.execute(
            "INSERT INTO resultados_analistas (analisis_id, tarea, contenido_json, fuentes_json, creado) "
            "VALUES (?,?,?,?,?)",
            (
                analisis_id,
                tarea,
                json.dumps(contenido, ensure_ascii=False),
                json.dumps(fuentes, ensure_ascii=False),
                momento,
            ),
        )


def leer_resultados_analistas(base, analisis_id: int) -> dict[str, dict]:
    filas = base.execute(
        "SELECT tarea, contenido_json, fuentes_json FROM resultados_analistas WHERE analisis_id=?",
        (analisis_id,),
    ).fetchall()
    salida: dict[str, dict] = {}
    for tarea, cont_j, fuen_j in filas:
        salida[str(tarea)] = {
            "contenido": json.loads(cont_j),
            "fuentes": json.loads(fuen_j),
        }
    return salida


def ultimo_analisis_con_analistas(base, corrida_id: int) -> tuple[int, int, dict[str, dict]] | None:
    """Devuelve `(analisis_id, version, {tarea: {contenido, fuentes}})` más reciente para la corrida."""
    filas = base.execute(
        "SELECT id, version FROM analisis_ia WHERE corrida_id=? ORDER BY id DESC",
        (corrida_id,),
    ).fetchall()
    for aid, ver in filas:
        res = leer_resultados_analistas(base, int(aid))
        if res:
            return int(aid), int(ver), res
    return None


def listar_analisis(base, corrida_id: int) -> list[dict]:
    filas = base.execute(
        "SELECT id, version, estado, proveedor, creado, terminado FROM analisis_ia "
        "WHERE corrida_id=? ORDER BY version DESC",
        (corrida_id,),
    ).fetchall()
    salida: list[dict] = []
    for aid, version, estado, proveedor, creado, terminado in filas:
        secciones = secciones_visibles(base, aid)
        salida.append(
            {
                "version": version,
                "estado": estado,
                "secciones_listas": sum(1 for s in secciones if s["estado"] == "lista"),
                "secciones_total": 8,
                "proveedor": proveedor,
                "creado": creado,
                "terminado": terminado,
            }
        )
    return salida


def elegir_variante(base, corrida_id: int, variante: str, analisis_version: int | None) -> dict:
    momento = ahora()
    with base:
        base.execute(
            "INSERT INTO elecciones_variante (corrida_id, variante, analisis_version, momento) VALUES (?,?,?,?)",
            (corrida_id, variante, analisis_version, momento),
        )
    return {"variante": variante, "analisis_version": analisis_version, "momento": momento}


def variante_vigente(base, corrida_id: int) -> tuple[str, int | None]:
    fila = base.execute(
        "SELECT variante, analisis_version FROM elecciones_variante WHERE corrida_id=? ORDER BY id DESC LIMIT 1",
        (corrida_id,),
    ).fetchone()
    return (fila[0], fila[1]) if fila else ("reglas", None)
