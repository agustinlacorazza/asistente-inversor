"""Repositorio SQLite del Observatorio económico (`documentos`, `clasificaciones`, salud y purga)."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from inversor.adaptadores.base import auditoria
from inversor.adaptadores.base.migraciones import ahora
from inversor.dominio.observatorio.documento import DocumentoNormalizado
from inversor.nucleo.fechas import a_fecha


def guardar_lote_fuente(
    base: Any,
    pares: Sequence[tuple[DocumentoNormalizado, dict[str, Any]]],
    *,
    version_clasificador: str,
    obtenido_iso: str | None = None,
) -> dict[str, Any]:
    """Guarda documentos y clasificaciones de una fuente en UNA transacción, deduplicando y enlazando correcciones."""
    momento = obtenido_iso or ahora()
    nuevos = 0
    duplicados = 0
    correcciones = 0
    ids: list[int] = []

    with base:
        for doc, clasif in pares:
            ya = base.execute(
                "SELECT id FROM documentos WHERE huella_url=? AND huella_contenido=?",
                (doc.huella_url, doc.huella_contenido),
            ).fetchone()
            if ya is not None:
                duplicados += 1
                continue

            prev = base.execute(
                "SELECT MAX(id) FROM documentos WHERE huella_url=?",
                (doc.huella_url,),
            ).fetchone()
            reemplaza_a = int(prev[0]) if prev and prev[0] is not None else None
            if reemplaza_a is not None:
                correcciones += 1

            pub_iso = doc.publicado.astimezone(timezone.utc).isoformat(timespec="seconds") if doc.publicado else None
            cur = base.execute(
                """INSERT INTO documentos (
                    fuente, origen, url, url_segura, huella_url, titulo, resumen, texto, texto_purgado,
                    idioma, ambito, oficial, publicado, obtenido, marcas_json, huella_contenido, reemplaza_a
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    doc.fuente,
                    doc.origen,
                    doc.url,
                    1 if doc.url_segura else 0,
                    doc.huella_url,
                    doc.titulo,
                    doc.resumen,
                    doc.texto,
                    None,
                    doc.idioma,
                    doc.ambito,
                    1 if doc.oficial else 0,
                    pub_iso,
                    momento,
                    json.dumps(list(doc.marcas), ensure_ascii=False),
                    doc.huella_contenido,
                    reemplaza_a,
                ),
            )
            doc_id = int(cur.lastrowid)
            base.execute(
                """INSERT INTO clasificaciones (
                    documento_id, version_clasificador, ejes_json, instrumentos_json, entidades_json, creado
                ) VALUES (?,?,?,?,?,?)""",
                (
                    doc_id,
                    version_clasificador,
                    json.dumps(clasif.get("ejes", []), ensure_ascii=False),
                    json.dumps(clasif.get("instrumentos", []), ensure_ascii=False),
                    json.dumps(clasif.get("entidades", []), ensure_ascii=False),
                    momento,
                ),
            )
            nuevos += 1
            ids.append(doc_id)

    return {"nuevos": nuevos, "duplicados": duplicados, "correcciones": correcciones, "ids": ids}


def listar_documentos_vigentes(
    base: Any,
    *,
    hasta_iso: str | None = None,
    desde_iso: str | None = None,
    fuente: str | None = None,
    limite: int = 500,
) -> list[dict[str, Any]]:
    """Lista documentos vigentes (excluyendo filas reemplazadas por una corrección posterior)."""
    conds = [
        "d.id NOT IN (SELECT reemplaza_a FROM documentos WHERE reemplaza_a IS NOT NULL)",
    ]
    params: list[Any] = []
    if desde_iso:
        conds.append("d.obtenido >= ?")
        params.append(desde_iso)
    if hasta_iso:
        conds.append("d.obtenido <= ?")
        params.append(hasta_iso)
    if fuente:
        conds.append("d.fuente = ?")
        params.append(fuente)

    where = " WHERE " + " AND ".join(conds)
    params.append(max(1, int(limite)))
    filas = base.execute(
        f"""SELECT d.id, d.fuente, d.origen, d.url, d.url_segura, d.huella_url, d.titulo, d.resumen,
                   d.texto, d.texto_purgado, d.idioma, d.ambito, d.oficial, d.publicado, d.obtenido,
                   d.marcas_json, d.huella_contenido, d.reemplaza_a,
                   c.ejes_json, c.instrumentos_json, c.entidades_json, c.version_clasificador
            FROM documentos d
            LEFT JOIN clasificaciones c ON c.documento_id = d.id
            {where}
            ORDER BY COALESCE(d.publicado, d.obtenido) DESC, d.id DESC
            LIMIT ?""",  # noqa: S608
        params,
    ).fetchall()
    salida: list[dict[str, Any]] = []
    for f in filas:
        salida.append(
            {
                "id": int(f[0]),
                "fuente": f[1],
                "origen": f[2],
                "url": f[3],
                "url_segura": bool(f[4]),
                "huella_url": f[5],
                "titulo": f[6],
                "resumen": f[7],
                "texto": f[8],
                "texto_purgado": f[9],
                "idioma": f[10],
                "ambito": f[11],
                "oficial": bool(f[12]),
                "publicado": f[13],
                "obtenido": f[14],
                "marcas": json.loads(f[15] or "[]"),
                "huella_contenido": f[16],
                "reemplaza_a": f[17],
                "ejes": json.loads(f[18] or "[]"),
                "instrumentos": json.loads(f[19] or "[]"),
                "entidades": json.loads(f[20] or "[]"),
                "version_clasificador": f[21],
            }
        )
    return salida


def registrar_salud_noticia(
    base: Any,
    *,
    fuente_id: str,
    ok: bool,
    duracion_ms: int,
    detalle: str | None = None,
    momento: str | None = None,
) -> None:
    ts = momento or ahora()
    with base:
        base.execute(
            "INSERT INTO salud_fuentes (momento, fuente, ok, desde_copia, antiguedad_dias, duracion_ms, detalle) "
            "VALUES (?,?,?,?,?,?,?)",
            (ts, f"noticias:{fuente_id}", 1 if ok else 0, 0, 0.0, int(duracion_ms), detalle),
        )


def salud_reciente_noticias(base: Any) -> dict[str, dict[str, Any]]:
    filas = base.execute(
        """SELECT s.fuente, s.momento, s.ok, s.duracion_ms, s.detalle
           FROM salud_fuentes s
           INNER JOIN (
               SELECT fuente, MAX(id) AS max_id
               FROM salud_fuentes
               WHERE fuente LIKE 'noticias:%'
               GROUP BY fuente
           ) ult ON ult.max_id = s.id"""
    ).fetchall()
    return {
        f[0].removeprefix("noticias:"): {
            "momento": f[1],
            "ok": bool(f[2]),
            "duracion_ms": f[3],
            "detalle": f[4],
        }
        for f in filas
    }


def feeds_vacios_consecutivos(base: Any, fuente_id: str) -> int:
    filas = base.execute(
        "SELECT ok, detalle FROM salud_fuentes WHERE fuente=? ORDER BY id DESC LIMIT 5",
        (f"noticias:{fuente_id}",),
    ).fetchall()
    cuenta = 0
    for ok, det in filas:
        if ok and det and "sin ítems" in det.lower():
            cuenta += 1
        else:
            break
    return cuenta


def ultimo_documento_por_fuente(base: Any) -> dict[str, str]:
    filas = base.execute("SELECT fuente, MAX(COALESCE(publicado, obtenido)) FROM documentos GROUP BY fuente").fetchall()
    return {str(f[0]): str(f[1]) for f in filas if f[1]}


def ultima_ingesta_momento(base: Any) -> str | None:
    fila = base.execute(
        "SELECT COALESCE(terminado, iniciado, creado) FROM trabajos "
        "WHERE tipo='ingesta_noticias' AND estado IN ('terminado','corriendo') "
        "ORDER BY creado DESC, rowid DESC LIMIT 1"
    ).fetchone()
    if fila and fila[0]:
        return str(fila[0])
    fila_s = base.execute("SELECT MAX(momento) FROM salud_fuentes WHERE fuente LIKE 'noticias:%'").fetchone()
    return str(fila_s[0]) if fila_s and fila_s[0] else None


def documentos_recientes(base: Any, *, desde_iso: str) -> int:
    """Cantidad de documentos vigentes publicados u obtenidos desde `desde_iso` (`GET /estado`)."""
    fila = base.execute(
        """SELECT COUNT(*) FROM documentos d
           WHERE d.id NOT IN (SELECT reemplaza_a FROM documentos WHERE reemplaza_a IS NOT NULL)
             AND COALESCE(d.publicado, d.obtenido) >= ?""",
        (str(desde_iso),),
    ).fetchone()
    return int(fila[0]) if fila else 0


def estado_observatorio(base: Any) -> dict[str, Any]:
    tot = int(base.execute("SELECT COUNT(*) FROM documentos").fetchone()[0])
    con_texto = int(base.execute("SELECT COUNT(*) FROM documentos WHERE texto IS NOT NULL").fetchone()[0])
    bytes_aprox = int(
        base.execute(
            "SELECT COALESCE(SUM(LENGTH(titulo) + COALESCE(LENGTH(resumen),0) + COALESCE(LENGTH(texto),0)), 0) "
            "FROM documentos"
        ).fetchone()[0]
    )
    return {
        "documentos_totales": tot,
        "documentos_con_texto": con_texto,
        "tamano_aprox_bytes": bytes_aprox,
        "ultima_ingesta": ultima_ingesta_momento(base),
        "salud": salud_reciente_noticias(base),
        "ultimos_por_fuente": ultimo_documento_por_fuente(base),
    }


def purgar_textos_antiguos(
    base: Any,
    *,
    retencion_meses: int = 36,
    ahora_dt: datetime | None = None,
    ahora: datetime | None = None,
) -> int:
    """Anula `texto` y graba `texto_purgado` en documentos mayores a `retencion_meses` con registro de auditoría."""
    ref = ahora_dt or ahora or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    corte = (ref - timedelta(days=int(retencion_meses) * 30)).astimezone(timezone.utc).isoformat(timespec="seconds")
    marca_purga = ref.astimezone(timezone.utc).isoformat(timespec="seconds")

    with base:
        cur = base.execute(
            """UPDATE documentos
               SET texto = NULL, texto_purgado = ?
               WHERE texto IS NOT NULL AND texto_purgado IS NULL AND obtenido <= ?""",
            (marca_purga, corte),
        )
        purgados = int(cur.rowcount or 0)
        if purgados > 0:
            auditoria.registrar(
                base,
                "observatorio.purga_texto",
                "documentos",
                {"purgados": purgados, "corte": corte},
            )
    return purgados


def _fila_a_doc(f: Sequence[Any]) -> dict[str, Any]:
    return {
        "id": int(f[0]),
        "fuente": f[1],
        "origen": f[2],
        "url": f[3],
        "url_segura": bool(f[4]),
        "huella_url": f[5],
        "titulo": f[6],
        "resumen": f[7],
        "texto": f[8],
        "texto_purgado": f[9],
        "idioma": f[10],
        "ambito": f[11],
        "oficial": bool(f[12]),
        "publicado": f[13],
        "obtenido": f[14],
        "marcas": json.loads(f[15] or "[]"),
        "huella_contenido": f[16],
        "reemplaza_a": f[17],
        "ejes": json.loads(f[18] or "[]"),
        "instrumentos": json.loads(f[19] or "[]"),
        "entidades": json.loads(f[20] or "[]"),
        "version_clasificador": f[21],
    }


def buscar_documentos(
    base: Any,
    *,
    eje: str | None = None,
    fuente: str | None = None,
    instrumento: str | None = None,
    ambito: str | None = None,
    oficial: bool | None = None,
    desde_iso: str | None = None,
    hasta_iso: str | None = None,
    texto: str | None = None,
    cursor: int | None = None,
    limite: int = 50,
) -> tuple[list[dict[str, Any]], int | None]:
    """Consulta paginada (`15/02` §7) sobre documentos vigentes con filtros combinables."""
    conds = ["d.id NOT IN (SELECT reemplaza_a FROM documentos WHERE reemplaza_a IS NOT NULL)"]
    params: list[Any] = []
    if fuente:
        conds.append("d.fuente = ?")
        params.append(fuente)
    if ambito:
        conds.append("d.ambito = ?")
        params.append(ambito)
    if oficial is not None:
        conds.append("d.oficial = ?")
        params.append(1 if oficial else 0)
    if desde_iso:
        conds.append("COALESCE(d.publicado, d.obtenido) >= ?")
        params.append(desde_iso)
    if hasta_iso:
        conds.append("COALESCE(d.publicado, d.obtenido) <= ? AND d.obtenido <= ?")
        params.extend((hasta_iso, hasta_iso))
    if eje:
        conds.append("c.ejes_json LIKE ?")
        params.append(f'%"{eje}"%')
    if instrumento:
        conds.append("c.instrumentos_json LIKE ?")
        params.append(f'%"{instrumento}"%')
    if texto and texto.strip():
        q = f"%{texto.strip().lower()}%"
        conds.append("(LOWER(d.titulo) LIKE ? OR LOWER(COALESCE(d.resumen,'')) LIKE ?)")
        params.extend((q, q))
    if cursor is not None:
        conds.append("d.id < ?")
        params.append(int(cursor))

    where = " WHERE " + " AND ".join(conds)
    tope = max(1, min(int(limite), 50))
    params.append(tope + 1)
    filas = base.execute(
        f"""SELECT d.id, d.fuente, d.origen, d.url, d.url_segura, d.huella_url, d.titulo, d.resumen,
                   d.texto, d.texto_purgado, d.idioma, d.ambito, d.oficial, d.publicado, d.obtenido,
                   d.marcas_json, d.huella_contenido, d.reemplaza_a,
                   c.ejes_json, c.instrumentos_json, c.entidades_json, c.version_clasificador
            FROM documentos d
            LEFT JOIN clasificaciones c ON c.documento_id = d.id
            {where}
            ORDER BY d.id DESC
            LIMIT ?""",  # noqa: S608
        params,
    ).fetchall()

    docs = [_fila_a_doc(f) for f in filas]
    if eje:
        docs = [d for d in docs if any(isinstance(ej, dict) and ej.get("eje") == eje for ej in d["ejes"])]
    if instrumento:
        docs = [d for d in docs if instrumento in d["instrumentos"]]

    sig_cursor = int(docs[tope - 1]["id"]) if len(docs) > tope else None
    return docs[:tope], sig_cursor


def leer_documento_por_id(base: Any, documento_id: int) -> dict[str, Any] | None:
    """Un documento por `id`, con su clasificación (`GET /documentos/{id}`)."""
    f = base.execute(
        """SELECT d.id, d.fuente, d.origen, d.url, d.url_segura, d.huella_url, d.titulo, d.resumen,
                  d.texto, d.texto_purgado, d.idioma, d.ambito, d.oficial, d.publicado, d.obtenido,
                  d.marcas_json, d.huella_contenido, d.reemplaza_a,
                  c.ejes_json, c.instrumentos_json, c.entidades_json, c.version_clasificador
           FROM documentos d
           LEFT JOIN clasificaciones c ON c.documento_id = d.id
           WHERE d.id = ?""",
        (int(documento_id),),
    ).fetchone()
    return _fila_a_doc(f) if f is not None else None


def leer_documentos_por_huellas_url(base: Any, huellas_url: Sequence[str]) -> dict[str, dict[str, Any]]:
    """Devuelve `{D{huella_url[:10]}: documento}` vigente para verificar citas contra resumen y cuerpo."""
    unicas = list(dict.fromkeys(str(h).strip() for h in huellas_url if str(h or "").strip()))
    if not unicas:
        return {}
    salida: dict[str, dict[str, Any]] = {}
    for i in range(0, len(unicas), 200):
        lote = unicas[i : i + 200]
        marcas = ",".join("?" for _ in lote)
        filas = base.execute(
            f"""SELECT d.id, d.fuente, d.origen, d.url, d.url_segura, d.huella_url, d.titulo, d.resumen,
                       d.texto, d.texto_purgado, d.idioma, d.ambito, d.oficial, d.publicado, d.obtenido
                FROM documentos d
                WHERE d.huella_url IN ({marcas})
                  AND d.id NOT IN (SELECT reemplaza_a FROM documentos WHERE reemplaza_a IS NOT NULL)
                ORDER BY d.id DESC""",  # noqa: S608
            lote,
        ).fetchall()
        for f in filas:
            h_url = str(f[5])
            tag = f"D{h_url[:10]}"
            if tag in salida:
                continue
            salida[tag] = {
                "id": int(f[0]),
                "fuente": f[1],
                "origen": f[2],
                "url": f[3],
                "url_segura": bool(f[4]),
                "huella_url": h_url,
                "titulo": f[6],
                "resumen": f[7],
                "texto": f[8],
                "texto_purgado": f[9],
                "idioma": f[10],
                "ambito": f[11],
                "oficial": bool(f[12]),
                "publicado": f[13],
                "obtenido": f[14],
            }
    return salida


def documentos_de_instrumento(
    base: Any,
    ticker: str,
    *,
    dias: int = 90,
    ahora_dt: datetime | None = None,
    limite: int = 20,
) -> list[dict[str, Any]]:
    """Lista menciones recientes de un instrumento sin incluir documentos posteriores a `ahora_dt`."""
    ref = ahora_dt or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    desde = (ref - timedelta(days=max(1, int(dias)))).astimezone(timezone.utc).isoformat(timespec="seconds")
    hasta = ref.astimezone(timezone.utc).isoformat(timespec="seconds")
    docs, _ = buscar_documentos(base, instrumento=ticker, desde_iso=desde, hasta_iso=hasta, limite=limite)
    return docs


def guardar_dossier(
    base: Any,
    dossier_dict: dict[str, Any],
    *,
    corrida_id: int | None,
    ahora_iso: str | None = None,
) -> int:
    """Guarda un dossier en `dossiers` de forma idempotente y devuelve su id."""
    perfil = str(dossier_dict["perfil"])
    huella = str(dossier_dict["huella"])
    with base:
        if corrida_id is None:
            ya = base.execute(
                "SELECT id FROM dossiers WHERE corrida_id IS NULL AND perfil=? AND huella=?",
                (perfil, huella),
            ).fetchone()
        else:
            ya = base.execute(
                "SELECT id FROM dossiers WHERE corrida_id=? AND perfil=? AND huella=?",
                (int(corrida_id), perfil, huella),
            ).fetchone()
        if ya is not None:
            return int(ya[0])

        cur = base.execute(
            """INSERT INTO dossiers (
                corrida_id, desde, hasta, version_clasificador, version_dossier, perfil,
                contenido_json, documentos, fuentes, huella, creado
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                int(corrida_id) if corrida_id is not None else None,
                str(dossier_dict["desde"]),
                str(dossier_dict["hasta"]),
                str(dossier_dict["version_clasificador"]),
                str(dossier_dict["version_dossier"]),
                perfil,
                json.dumps(dossier_dict, sort_keys=True, ensure_ascii=False),
                int(dossier_dict["documentos"]),
                int(dossier_dict["fuentes"]),
                huella,
                ahora_iso or ahora(),
            ),
        )
        return int(cur.lastrowid)


def _fila_a_dossier(fila: Sequence[Any] | None) -> dict[str, Any] | None:
    if fila is None:
        return None
    contenido = json.loads(fila[7])
    return {
        "id": int(fila[0]),
        "corrida_id": fila[1],
        "desde": fila[2],
        "hasta": fila[3],
        "version_clasificador": fila[4],
        "version_dossier": fila[5],
        "perfil": fila[6],
        "contenido": contenido,
        "documentos": int(fila[8]),
        "fuentes": int(fila[9]),
        "huella": fila[10],
        "creado": fila[11],
    }


def leer_dossier(base: Any, corrida_id: int, *, perfil: str = "normal") -> dict[str, Any] | None:
    fila = base.execute(
        """SELECT id, corrida_id, desde, hasta, version_clasificador, version_dossier, perfil,
                  contenido_json, documentos, fuentes, huella, creado
           FROM dossiers
           WHERE corrida_id=? AND perfil=?
           ORDER BY id DESC LIMIT 1""",
        (int(corrida_id), perfil),
    ).fetchone()
    return _fila_a_dossier(fila)


def leer_dossier_por_huella(base: Any, huella: str, *, perfil: str = "normal") -> dict[str, Any] | None:
    fila = base.execute(
        """SELECT id, corrida_id, desde, hasta, version_clasificador, version_dossier, perfil,
                  contenido_json, documentos, fuentes, huella, creado
           FROM dossiers
           WHERE huella=? AND perfil=?
           ORDER BY id DESC LIMIT 1""",
        (huella, perfil),
    ).fetchone()
    return _fila_a_dossier(fila)


def _fila_a_hecho(f: Sequence[Any]) -> dict[str, Any]:
    return {
        "id": int(f[0]),
        "analisis_id": int(f[1]),
        "dossier_id": int(f[2]),
        "eje": f[3],
        "codigo": f[4],
        "estado": f[5],
        "motivo": f[6],
        "contenido": json.loads(f[7]),
        "huella_bloque": f[8],
        "huella_textos": f[9],
        "proveedor": f[10],
        "modelo": f[11],
        "reutilizado_de": f[12],
        "creado": f[13],
    }


def guardar_lote_hechos(
    base: Any,
    *,
    analisis_id: int,
    dossier_id: int,
    registros: Sequence[Mapping[str, Any]],
    creado_iso: str | None = None,
) -> list[int]:
    """Inserta hechos válidos y descartados en una transacción."""
    ts = creado_iso or ahora()
    ids: list[int] = []
    with base:
        for reg in registros:
            cur = base.execute(
                """INSERT INTO hechos (
                    analisis_id, dossier_id, eje, codigo, estado, motivo, contenido_json,
                    huella_bloque, huella_textos, proveedor, modelo, reutilizado_de, creado
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    int(analisis_id),
                    int(dossier_id),
                    str(reg["eje"]),
                    reg.get("codigo"),
                    str(reg["estado"]),
                    reg.get("motivo"),
                    json.dumps(reg["contenido"], ensure_ascii=False, sort_keys=True),
                    str(reg["huella_bloque"]),
                    str(reg["huella_textos"]),
                    reg.get("proveedor"),
                    reg.get("modelo"),
                    reg.get("reutilizado_de"),
                    ts,
                ),
            )
            ids.append(int(cur.lastrowid))
    return ids


def buscar_hechos_reutilizables(
    base: Any,
    *,
    huella_bloque: str,
    huella_textos: str,
    modelo: str | None = None,
) -> list[dict[str, Any]]:
    """Devuelve los hechos del último análisis con el mismo bloque, texto del sistema y modelo."""
    if modelo is not None:
        ref = base.execute(
            """SELECT analisis_id FROM hechos
               WHERE huella_bloque=? AND huella_textos=? AND modelo=?
               ORDER BY id DESC LIMIT 1""",
            (huella_bloque, huella_textos, modelo),
        ).fetchone()
    else:
        ref = base.execute(
            """SELECT analisis_id FROM hechos
               WHERE huella_bloque=? AND huella_textos=?
               ORDER BY id DESC LIMIT 1""",
            (huella_bloque, huella_textos),
        ).fetchone()
    if ref is None:
        return []
    filas = base.execute(
        """SELECT id, analisis_id, dossier_id, eje, codigo, estado, motivo, contenido_json,
                  huella_bloque, huella_textos, proveedor, modelo, reutilizado_de, creado
           FROM hechos
           WHERE analisis_id=? AND huella_bloque=? AND huella_textos=?
           ORDER BY id ASC""",
        (int(ref[0]), huella_bloque, huella_textos),
    ).fetchall()
    return [_fila_a_hecho(f) for f in filas]


def listar_hechos_analisis(
    base: Any,
    analisis_id: int,
    *,
    incluir_descartados: bool = False,
) -> list[dict[str, Any]]:
    """Lista los hechos asociados a un `analisis_id`, excluyendo descartados salvo pedido explícito."""
    cond_estado = "" if incluir_descartados else " AND estado='valido'"
    filas = base.execute(
        f"""SELECT id, analisis_id, dossier_id, eje, codigo, estado, motivo, contenido_json,
                   huella_bloque, huella_textos, proveedor, modelo, reutilizado_de, creado
            FROM hechos
            WHERE analisis_id=?{cond_estado}
            ORDER BY eje ASC, id ASC""",  # noqa: S608
        (int(analisis_id),),
    ).fetchall()
    return [_fila_a_hecho(f) for f in filas]


def _fila_a_tesis(f: Sequence[Any] | None) -> dict[str, Any] | None:
    if f is None:
        return None
    return {
        "id": int(f[0]),
        "analisis_id": int(f[1]),
        "corrida_id": int(f[2]),
        "dossier_id": f[3],
        "tesis_anterior_id": f[4],
        "fecha": f[5],
        "estado": f[6],
        "contenido": json.loads(f[7]),
        "revision": json.loads(f[8]) if f[8] else None,
        "quitadas": int(f[9]),
        "proveedor": f[10],
        "modelo": f[11],
        "huella": f[12],
        "creado": f[13],
    }


def _insertar_senales(
    base: Any,
    *,
    tesis_id: int,
    fecha_tesis: str,
    senales: Sequence[Mapping[str, Any]],
    creado_iso: str,
) -> int:
    """Inserta las señales de una tesis en `senales` (M-O3, `15/06` §3), idempotente por `(tesis_id, codigo)`."""
    if not fecha_tesis:
        return 0
    fecha_dt = a_fecha(fecha_tesis)
    insertadas = 0
    for i, sen in enumerate(senales, start=1):
        plazo = int(sen["plazo_dias"])
        vence = (fecha_dt + timedelta(days=plazo)).isoformat()
        cur = base.execute(
            """INSERT OR IGNORE INTO senales (
                tesis_id, codigo, serie, condicion, magnitud, plazo_dias, escenario, descripcion, vence, creado
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                int(tesis_id),
                f"S{i}",
                str(sen["serie"]),
                str(sen["condicion"]),
                str(sen["magnitud"]),
                plazo,
                str(sen["escenario"]),
                str(sen["descripcion"]),
                vence,
                creado_iso,
            ),
        )
        if cur.rowcount:
            insertadas += 1
    return insertadas


def migrar_senales_desde_tesis(base: Any, *, creado_iso: str | None = None) -> int:
    """Copia idempotente de `tesis.contenido_json.senales` a la tabla `senales` (M-O3, `15/06` §3).

    Se usa para poblar `senales` a partir de tesis guardadas antes de que esta tabla existiera
    (E27 solo escribía en `tesis.contenido_json`); no modifica `tesis`.
    """
    momento = creado_iso or ahora()
    total = 0
    filas = base.execute("SELECT id, fecha, contenido_json FROM tesis").fetchall()
    for tesis_id, fecha, contenido_json in filas:
        contenido = json.loads(contenido_json)
        senales = contenido.get("senales") or []
        total += _insertar_senales(
            base, tesis_id=int(tesis_id), fecha_tesis=str(fecha), senales=senales, creado_iso=momento
        )
    return total


def guardar_tesis(
    base: Any,
    tesis_dict: dict[str, Any],
    *,
    analisis_id: int,
    corrida_id: int,
    dossier_id: int | None,
    tesis_anterior_id: int | None,
    fecha: str,
    estado: str,
    revision: dict[str, Any] | None,
    quitadas: int,
    proveedor: str | None,
    modelo: str | None,
    huella: str,
    creado_iso: str | None = None,
) -> int:
    """Guarda la tesis del pensador para un análisis (una por `analisis_id`, solo agregar)."""
    momento = creado_iso or ahora()
    with base:
        cur = base.execute(
            """INSERT INTO tesis (
                analisis_id, corrida_id, dossier_id, tesis_anterior_id, fecha, estado,
                contenido_json, revision_json, quitadas, proveedor, modelo, huella, creado
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                int(analisis_id),
                int(corrida_id),
                int(dossier_id) if dossier_id is not None else None,
                int(tesis_anterior_id) if tesis_anterior_id is not None else None,
                str(fecha),
                str(estado),
                json.dumps(tesis_dict, ensure_ascii=False, sort_keys=True),
                json.dumps(revision, ensure_ascii=False, sort_keys=True) if revision is not None else None,
                int(quitadas),
                proveedor,
                modelo,
                str(huella),
                momento,
            ),
        )
        tesis_id = int(cur.lastrowid)
        tabla_senales = base.execute("SELECT 1 FROM sqlite_master WHERE name='senales'").fetchone()
        if tabla_senales is not None:
            _insertar_senales(
                base,
                tesis_id=tesis_id,
                fecha_tesis=str(fecha),
                senales=tesis_dict.get("senales") or (),
                creado_iso=momento,
            )
        return tesis_id


def leer_tesis_de_analisis(base: Any, analisis_id: int) -> dict[str, Any] | None:
    fila = base.execute(
        """SELECT id, analisis_id, corrida_id, dossier_id, tesis_anterior_id, fecha, estado,
                  contenido_json, revision_json, quitadas, proveedor, modelo, huella, creado
           FROM tesis WHERE analisis_id=?""",
        (int(analisis_id),),
    ).fetchone()
    return _fila_a_tesis(fila)


def leer_tesis_mas_reciente(base: Any) -> dict[str, Any] | None:
    """La última tesis guardada en cualquier corrida (`GET /tesis` sin `corrida`)."""
    fila = base.execute(
        """SELECT t.id, t.analisis_id, t.corrida_id, t.dossier_id, t.tesis_anterior_id, t.fecha, t.estado,
                  t.contenido_json, t.revision_json, t.quitadas, t.proveedor, t.modelo, t.huella, t.creado
           FROM tesis t
           JOIN corridas c ON c.id = t.corrida_id
           ORDER BY c.fecha DESC, t.id DESC LIMIT 1"""
    ).fetchone()
    return _fila_a_tesis(fila)


def leer_tesis_de_corrida(base: Any, corrida_id: int) -> dict[str, Any] | None:
    """La tesis de **esta** corrida, si la tiene (`GET /tesis?corrida=`, distinto de `leer_ultima_tesis`)."""
    fila = base.execute(
        """SELECT id, analisis_id, corrida_id, dossier_id, tesis_anterior_id, fecha, estado,
                  contenido_json, revision_json, quitadas, proveedor, modelo, huella, creado
           FROM tesis WHERE corrida_id=?
           ORDER BY id DESC LIMIT 1""",
        (int(corrida_id),),
    ).fetchone()
    return _fila_a_tesis(fila)


def leer_ultima_tesis(base: Any, corrida_id: int) -> dict[str, Any] | None:
    """Última tesis guardada en una corrida **anterior** a `corrida_id` (memoria entre meses, `15/03` §6)."""
    fila = base.execute(
        """SELECT t.id, t.analisis_id, t.corrida_id, t.dossier_id, t.tesis_anterior_id, t.fecha, t.estado,
                  t.contenido_json, t.revision_json, t.quitadas, t.proveedor, t.modelo, t.huella, t.creado
           FROM tesis t
           JOIN corridas c ON c.id = t.corrida_id
           JOIN corridas c_actual ON c_actual.id = ?
           WHERE c.fecha < c_actual.fecha
           ORDER BY c.fecha DESC, t.id DESC LIMIT 1""",
        (int(corrida_id),),
    ).fetchone()
    return _fila_a_tesis(fila)


def listar_senales_pendientes(base: Any, *, fecha_corrida: str, version_metodo: str) -> list[dict[str, Any]]:
    """Señales vencidas (`vence <= fecha_corrida`) sin evaluación con `version_metodo` (`15/04` §5)."""
    filas = base.execute(
        """SELECT s.id, s.tesis_id, s.codigo, s.serie, s.condicion, s.magnitud, s.plazo_dias, s.escenario,
                  s.descripcion, s.vence, t.fecha AS fecha_tesis, t.corrida_id
           FROM senales s
           JOIN tesis t ON t.id = s.tesis_id
           WHERE s.vence <= ?
             AND NOT EXISTS (
                 SELECT 1 FROM evaluaciones_senal e WHERE e.senal_id = s.id AND e.version_metodo = ?
             )
           ORDER BY s.vence ASC, s.id ASC""",
        (str(fecha_corrida), str(version_metodo)),
    ).fetchall()
    return [
        {
            "id": int(f[0]),
            "tesis_id": int(f[1]),
            "codigo": f[2],
            "serie": f[3],
            "condicion": f[4],
            "magnitud": f[5],
            "plazo_dias": int(f[6]),
            "escenario": f[7],
            "descripcion": f[8],
            "vence": f[9],
            "fecha_tesis": f[10],
            "corrida_id": int(f[11]),
        }
        for f in filas
    ]


def guardar_evaluacion_senal(
    base: Any,
    *,
    senal_id: int,
    corrida_id: int,
    version_metodo: str,
    valor_inicio: float | None,
    valor_fin: float | None,
    cambio: float | None,
    sigma: float | None,
    cambio_en_sigmas: float | None,
    ventanas: int | None,
    resultado: str,
    procedencia: Mapping[str, Any],
    creado_iso: str | None = None,
) -> int:
    """Guarda la evaluación de una señal, idempotente por `(senal_id, version_metodo)` (M-O3)."""
    with base:
        ya = base.execute(
            "SELECT id FROM evaluaciones_senal WHERE senal_id=? AND version_metodo=?",
            (int(senal_id), str(version_metodo)),
        ).fetchone()
        if ya is not None:
            return int(ya[0])
        cur = base.execute(
            """INSERT INTO evaluaciones_senal (
                senal_id, corrida_id, version_metodo, valor_inicio, valor_fin, cambio, sigma,
                cambio_en_sigmas, ventanas, resultado, procedencia_json, creado
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                int(senal_id),
                int(corrida_id),
                str(version_metodo),
                str(valor_inicio) if valor_inicio is not None else None,
                str(valor_fin) if valor_fin is not None else None,
                str(cambio) if cambio is not None else None,
                str(sigma) if sigma is not None else None,
                str(cambio_en_sigmas) if cambio_en_sigmas is not None else None,
                int(ventanas) if ventanas is not None else None,
                str(resultado),
                json.dumps(dict(procedencia), ensure_ascii=False, sort_keys=True),
                creado_iso or ahora(),
            ),
        )
        return int(cur.lastrowid)


def listar_evaluaciones_con_senal(base: Any, *, tesis_id: int | None = None) -> list[dict[str, Any]]:
    """Evaluaciones con los datos de su señal (escenario incluido), para el tablero de aciertos."""
    cond = " WHERE s.tesis_id = ?" if tesis_id is not None else ""
    params: tuple[Any, ...] = (int(tesis_id),) if tesis_id is not None else ()
    filas = base.execute(
        f"""SELECT e.id, e.senal_id, s.tesis_id, s.codigo, s.serie, s.escenario, e.version_metodo,
                   e.cambio_en_sigmas, e.resultado, e.creado
            FROM evaluaciones_senal e
            JOIN senales s ON s.id = e.senal_id
            {cond}
            ORDER BY e.id ASC""",  # noqa: S608
        params,
    ).fetchall()
    return [
        {
            "id": int(f[0]),
            "senal_id": int(f[1]),
            "tesis_id": int(f[2]),
            "codigo": f[3],
            "serie": f[4],
            "escenario": f[5],
            "version_metodo": f[6],
            "cambio_en_sigmas": f[7],
            "resultado": f[8],
            "creado": f[9],
        }
        for f in filas
    ]


def listar_senales(base: Any, *, estado: str | None = None, tesis_id: int | None = None) -> list[dict[str, Any]]:
    """Señales con su última evaluación si la tienen (`GET /senales`); `estado` filtra sobre ese resultado."""
    conds: list[str] = []
    params: list[Any] = []
    if tesis_id is not None:
        conds.append("s.tesis_id = ?")
        params.append(int(tesis_id))
    if estado == "pendiente":
        conds.append("e.id IS NULL")
    elif estado is not None:
        conds.append("e.resultado = ?")
        params.append(str(estado))
    where = (" WHERE " + " AND ".join(conds)) if conds else ""
    filas = base.execute(
        f"""SELECT s.id, s.tesis_id, s.codigo, s.serie, s.condicion, s.magnitud, s.plazo_dias, s.escenario,
                   s.descripcion, s.vence, t.corrida_id,
                   e.resultado, e.cambio_en_sigmas, e.valor_inicio, e.valor_fin, e.sigma, e.ventanas, e.creado
            FROM senales s
            JOIN tesis t ON t.id = s.tesis_id
            LEFT JOIN evaluaciones_senal e
                ON e.id = (SELECT e2.id FROM evaluaciones_senal e2 WHERE e2.senal_id = s.id ORDER BY e2.id DESC LIMIT 1)
            {where}
            ORDER BY s.vence DESC, s.id DESC""",  # noqa: S608
        params,
    ).fetchall()
    return [
        {
            "id": int(f[0]),
            "tesis_id": int(f[1]),
            "codigo": f[2],
            "serie": f[3],
            "condicion": f[4],
            "magnitud": f[5],
            "plazo_dias": int(f[6]),
            "escenario": f[7],
            "descripcion": f[8],
            "vence": f[9],
            "corrida_id": int(f[10]),
            "resultado": f[11],
            "cambio_en_sigmas": f[12],
            "valor_inicio": f[13],
            "valor_fin": f[14],
            "sigma": f[15],
            "ventanas": int(f[16]) if f[16] is not None else None,
            "evaluado": f[17],
        }
        for f in filas
    ]


def listar_resumen_tesis(base: Any, *, limite: int = 24) -> list[dict[str, Any]]:
    """Historial de tesis (`GET /tesis/historial`): mapa de ejes resumido, lo más reciente primero."""
    filas = base.execute(
        """SELECT id, analisis_id, corrida_id, fecha, estado, contenido_json, creado
           FROM tesis
           ORDER BY fecha DESC, id DESC
           LIMIT ?""",
        (max(1, min(int(limite), 24)),),
    ).fetchall()
    resumenes = []
    for tesis_id, analisis_id, corrida_id, fecha, estado, contenido_json, creado in filas:
        contenido = json.loads(contenido_json)
        mapa_ejes = [
            {"eje": e.get("eje"), "estado": e.get("estado"), "conviccion": e.get("conviccion")}
            for e in (contenido.get("ejes") or [])
        ]
        resumenes.append(
            {
                "id": int(tesis_id),
                "analisis_id": int(analisis_id),
                "corrida_id": int(corrida_id),
                "fecha": fecha,
                "estado": estado,
                "mapa_ejes": mapa_ejes,
                "creado": creado,
            }
        )
    return resumenes
