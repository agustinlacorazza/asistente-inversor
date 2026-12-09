"""Repositorio SQLite del Observatorio económico (`documentos`, `clasificaciones`, salud y purga)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from inversor.adaptadores.base import auditoria
from inversor.adaptadores.base.migraciones import ahora
from inversor.dominio.observatorio.documento import DocumentoNormalizado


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
