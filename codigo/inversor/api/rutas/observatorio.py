"""Rutas `/api/v1/observatorio/*` (E29, `15/06` §5)."""

from __future__ import annotations

import hashlib
import time
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Query, Request

from inversor.api import dependencias as deps
from inversor.api.errores import CandidatoProblema, ErrorAPI
from inversor.api.esquemas.comunes import Cifra, ProcedenciaAPI, a_momento
from inversor.api.esquemas.observatorio import (
    CandidatoFeedAPI,
    CitaAPI,
    DocumentoAPI,
    DocumentoDetalleAPI,
    EfectoAPI,
    EjeAPI,
    EscenarioAciertosAPI,
    EscenarioAPI,
    EstadoObservatorioAPI,
    EstudioGuardadoAPI,
    EstudioResumenAPI,
    EstudioVigenteAPI,
    EventoAgendaAPI,
    FuenteAPI,
    FuentePatchPedido,
    FuentePostPedido,
    HechoAPI,
    HistoriaAPI,
    IngestaPedido,
    IngestaRespuesta,
    LecturaLanzadaAPI,
    ListaDocumentosAPI,
    PanoramaAPI,
    PedidoEstudioAPI,
    PedidoLecturaAPI,
    PruebaFuenteAPI,
    ResumenEjeAPI,
    ResumenTesisAPI,
    SaludFuenteAPI,
    SenalAPI,
    TableroAciertosAPI,
    TesisAPI,
)
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion.trabajos import CarrilOcupado
from inversor.config.carga import (
    activar_fuente_usuario,
    agregar_fuente_usuario,
    cargar_agenda,
    cargar_ejes,
    cargar_fuentes_noticias,
    cargar_observatorio,
    marcar_fuente_verificada,
)
from inversor.dominio.observatorio.agenda import construir_agenda
from inversor.dominio.observatorio.historias import agrupar_historias
from inversor.dominio.observatorio.seguimiento import tablero_aciertos
from inversor.nucleo.errores import ErrorConfiguracion, FuenteNoEsFeed, FuenteNoLegible
from inversor.nucleo.fechas import ahora_utc, hoy

router = APIRouter(tags=["observatorio"])


def _doc_a_api(d: dict[str, Any]) -> DocumentoAPI:
    ejes = sorted({str(e.get("eje") if isinstance(e, dict) else e) for e in (d.get("ejes") or ())})
    return DocumentoAPI(
        id=d["id"],
        fuente=d["fuente"],
        titulo=d["titulo"],
        resumen=d["resumen"],
        idioma=d["idioma"],
        ambito=d["ambito"],
        oficial=d["oficial"],
        url=d["url"],
        url_segura=d["url_segura"],
        publicado=d["publicado"],
        obtenido=d["obtenido"],
        ejes=ejes,
        instrumentos=list(d.get("instrumentos") or ()),
        marcas=list(d.get("marcas") or ()),
    )


@router.get("/api/v1/observatorio/estado", response_model=EstadoObservatorioAPI)
def obtener_estado_observatorio() -> EstadoObservatorioAPI:
    repo = deps.abrir_repositorio()
    try:
        bruto = deps.observatorio_repo.estado_observatorio(repo.conexion)
        cfg = cargar_observatorio()
        fuentes = cargar_fuentes_noticias()
        desde = (hoy() - timedelta(days=cfg.ventana_ingesta_dias)).isoformat()
        del_periodo = deps.observatorio_repo.documentos_recientes(repo.conexion, desde_iso=desde)
        activo_calculo = repo.trabajo_activo_en_carril("calculo")
    finally:
        repo.cerrar()
    ingesta_en_curso = bool(activo_calculo and activo_calculo.get("tipo") == "ingesta_noticias")
    return EstadoObservatorioAPI(
        ultima_ingesta=bruto["ultima_ingesta"],
        ingesta_en_curso=ingesta_en_curso,
        fuentes_activas=sum(1 for f in fuentes.fuentes if f.activa),
        documentos_del_periodo=del_periodo,
        tamano_mb=round(bruto["tamano_aprox_bytes"] / (1024 * 1024), 3),
        salud=bruto["salud"],
    )


@router.post("/api/v1/observatorio/ingesta", status_code=202, response_model=IngestaRespuesta)
def iniciar_ingesta(pedido: IngestaPedido, request: Request) -> IngestaRespuesta:
    repo = deps.abrir_repositorio()
    try:
        cfg = cargar_observatorio()
        ultima_iso = deps.observatorio_repo.ultima_ingesta_momento(repo.conexion)
    finally:
        repo.cerrar()
    minimo_min = cfg.ingesta_min_intervalo_min
    if not pedido.completo and ultima_iso and minimo_min > 0:
        ultima_dt = a_momento(ultima_iso)
        if ultima_dt is not None:
            transcurrido_s = (ahora_utc() - ultima_dt).total_seconds()
            if transcurrido_s < minimo_min * 60:
                proxima = ultima_dt + timedelta(minutes=minimo_min)
                hhmm = proxima.astimezone(ahora_utc().tzinfo).strftime("%H:%M")
                raise ErrorAPI(
                    "observatorio_ingesta_reciente",
                    429,
                    "Actualización reciente",
                    f"Las noticias se actualizaron hace menos de {minimo_min} minutos. Probá a las {hhmm}.",
                    reintentar_en_s=max(0, int(minimo_min * 60 - transcurrido_s)),
                )
    est = obtener_estado(request)
    try:
        creado = est.gestor.lanzar("ingesta_noticias", {"fuente": pedido.fuente, "completo": pedido.completo})
    except CarrilOcupado as exc:
        raise ErrorAPI("carril_ocupado", 409, "Ya hay una tarea en curso", str(exc), trabajo_id=exc.trabajo_id) from exc
    return IngestaRespuesta(trabajo_id=str(creado["trabajo_id"]))


@router.get("/api/v1/observatorio/documentos", response_model=ListaDocumentosAPI)
def buscar_documentos_ruta(
    eje: str | None = Query(default=None),
    fuente: str | None = Query(default=None),
    instrumento: str | None = Query(default=None),
    ambito: str | None = Query(default=None),
    oficial: bool | None = Query(default=None),
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
    q: str | None = Query(default=None, max_length=80),
    cursor: int | None = Query(default=None),
) -> ListaDocumentosAPI:
    repo = deps.abrir_repositorio()
    try:
        items, siguiente = deps.observatorio_repo.buscar_documentos(
            repo.conexion,
            eje=eje,
            fuente=fuente,
            instrumento=instrumento,
            ambito=ambito,
            oficial=oficial,
            desde_iso=desde.isoformat() if desde else None,
            hasta_iso=hasta.isoformat() if hasta else None,
            texto=q,
            cursor=cursor,
        )
    finally:
        repo.cerrar()
    return ListaDocumentosAPI(items=[_doc_a_api(d) for d in items], siguiente=siguiente)


@router.get("/api/v1/observatorio/documentos/{documento_id}", response_model=DocumentoDetalleAPI)
def leer_documento_ruta(documento_id: int) -> DocumentoDetalleAPI:
    repo = deps.abrir_repositorio()
    try:
        doc = deps.observatorio_repo.leer_documento_por_id(repo.conexion, documento_id)
    finally:
        repo.cerrar()
    if doc is None:
        raise ErrorAPI("observatorio_documento_no_encontrado", 404, "No encontrado", "No se encontró la noticia.")
    base = _doc_a_api(doc)
    extracto = str(doc.get("texto") or doc.get("resumen") or "")[:500] or None
    return DocumentoDetalleAPI(**base.model_dump(), extracto=extracto)


@router.get("/api/v1/observatorio/historias", response_model=list[HistoriaAPI])
def listar_historias(
    eje: str | None = Query(default=None),
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
) -> list[HistoriaAPI]:
    repo = deps.abrir_repositorio()
    try:
        docs, _ = deps.observatorio_repo.buscar_documentos(
            repo.conexion,
            eje=eje,
            desde_iso=desde.isoformat() if desde else None,
            hasta_iso=hasta.isoformat() if hasta else None,
            limite=50,
        )
        cfg = cargar_observatorio()
    finally:
        repo.cerrar()
    historias = agrupar_historias(docs, eje=eje, observatorio_cfg=cfg)
    return [
        HistoriaAPI(
            eje=h["eje"],
            titulo=h["titulo"],
            oficial=h["oficial"],
            relevancia=float(h["relevancia"]),
            ultima_fecha=h["ultima_fecha"],
            fuentes_unicas=h["fuentes_unicas"],
            documentos=[d["id"] for d in h["documentos"]],
        )
        for h in historias
    ]


@router.get("/api/v1/observatorio/agenda", response_model=list[EventoAgendaAPI])
def listar_agenda(
    eje: str | None = Query(default=None),
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
) -> list[EventoAgendaAPI]:
    agenda = cargar_agenda()
    cfg = cargar_observatorio()
    desde_ef = desde or hoy()
    hasta_ef = hasta or (desde_ef + timedelta(days=max(60, cfg.dossier.agenda_dias)))
    eventos = construir_agenda(
        desde_ef,
        hasta_ef,
        eventos_config=agenda.eventos,
        bonos_datos=deps.config("bonos"),
        eje=eje,
    )
    return [EventoAgendaAPI(**ev) for ev in eventos]


@router.get("/api/v1/observatorio/dossier")
def leer_dossier_ruta(corrida: int = Query(...)) -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        dossier = deps.observatorio_repo.leer_dossier(repo.conexion, corrida)
    finally:
        repo.cerrar()
    if dossier is None:
        raise ErrorAPI(
            "observatorio_sin_dossier", 404, "Sin material", "Esta corrida no tiene material del Observatorio."
        )
    return {
        "corrida_id": corrida,
        "fecha": dossier.get("fecha") or dossier.get("hasta") or dossier.get("creado"),
        "contenido": dossier.get("contenido"),
    }


def _tesis_a_api(tesis: dict[str, Any], hechos: list[dict[str, Any]]) -> TesisAPI:
    c = tesis["contenido"]
    panorama = c.get("panorama") or {"nacional": "s/d", "internacional": "s/d"}
    return TesisAPI(
        id=tesis["id"],
        analisis_id=tesis["analisis_id"],
        corrida_id=tesis["corrida_id"],
        fecha=tesis["fecha"],
        estado=tesis["estado"],
        panorama=PanoramaAPI(
            nacional=panorama.get("nacional", "s/d"), internacional=panorama.get("internacional", "s/d")
        ),
        ejes=[
            {
                "eje": e.get("eje"),
                "estado": e.get("estado"),
                "conviccion": e.get("conviccion"),
                "lectura": e.get("lectura", ""),
                "a_favor": e.get("a_favor") or [],
                "en_contra": e.get("en_contra") or [],
                "cambiaria_mi_vision": e.get("cambiaria_mi_vision", ""),
            }
            for e in (c.get("ejes") or ())
        ],
        escenarios=[
            EscenarioAPI(
                nombre=esc["nombre"],
                verosimilitud=esc["verosimilitud"],
                narrativa=esc["narrativa"],
                disparadores=esc.get("disparadores") or [],
                implicancias=[
                    {"clase": i["clase"], "efecto": i["efecto"], "por_que": i["por_que"]}
                    for i in (esc.get("implicancias") or ())
                ],
            )
            for esc in (c.get("escenarios") or ())
        ],
        senales=[
            {
                "serie": s["serie"],
                "condicion": s["condicion"],
                "magnitud": s["magnitud"],
                "plazo_dias": s["plazo_dias"],
                "escenario": s["escenario"],
                "descripcion": s["descripcion"],
            }
            for s in (c.get("senales") or ())
        ],
        cambios_vs_anterior=[
            {"eje": x["eje"], "antes": x["antes"], "ahora": x["ahora"], "por_que": x["por_que"]}
            for x in (c.get("cambios_vs_anterior") or ())
        ],
        incertidumbres=list(c.get("incertidumbres") or ()),
        autocritica=str(c.get("autocritica") or ""),
        hechos=[
            HechoAPI(
                codigo=h["contenido"]["codigo"],
                eje=h["contenido"]["eje"],
                afirmacion=h["contenido"]["afirmacion"],
                tipo=h["contenido"]["tipo"],
                actores=h["contenido"].get("actores") or [],
                efecto=EfectoAPI(**h["contenido"]["efecto"]),
                confianza=h["contenido"]["confianza"],
                fuentes_distintas=h["contenido"]["fuentes_distintas"],
                citas=[CitaAPI(**cita) for cita in h["contenido"].get("citas") or ()],
            )
            for h in hechos
        ],
    )


@router.get("/api/v1/observatorio/tesis", response_model=TesisAPI)
def leer_tesis_ruta(corrida: int | None = Query(default=None)) -> TesisAPI:
    repo = deps.abrir_repositorio()
    try:
        tesis = (
            deps.observatorio_repo.leer_tesis_de_corrida(repo.conexion, corrida)
            if corrida is not None
            else deps.observatorio_repo.leer_tesis_mas_reciente(repo.conexion)
        )
        hechos = (
            deps.observatorio_repo.listar_hechos_analisis(repo.conexion, tesis["analisis_id"])
            if tesis is not None
            else []
        )
    finally:
        repo.cerrar()
    if tesis is None:
        raise ErrorAPI(
            "observatorio_sin_tesis",
            404,
            "Sin lectura de la IA",
            "Todavía no hay una lectura de la IA para esta corrida.",
        )
    return _tesis_a_api(tesis, hechos)


@router.get("/api/v1/observatorio/tesis/historial", response_model=list[ResumenTesisAPI])
def listar_historial_tesis(limite: int = Query(default=24, ge=1, le=24)) -> list[ResumenTesisAPI]:
    repo = deps.abrir_repositorio()
    try:
        resumenes = deps.observatorio_repo.listar_resumen_tesis(repo.conexion, limite=limite)
    finally:
        repo.cerrar()
    return [
        ResumenTesisAPI(
            id=r["id"],
            corrida_id=r["corrida_id"],
            fecha=r["fecha"],
            estado=r["estado"],
            mapa_ejes=[ResumenEjeAPI(**e) for e in r["mapa_ejes"]],
        )
        for r in resumenes
    ]


@router.get("/api/v1/observatorio/senales", response_model=list[SenalAPI])
def listar_senales_ruta(
    estado: str | None = Query(default=None), tesis: int | None = Query(default=None)
) -> list[SenalAPI]:
    repo = deps.abrir_repositorio()
    try:
        senales = deps.observatorio_repo.listar_senales(repo.conexion, estado=estado, tesis_id=tesis)
    finally:
        repo.cerrar()
    salida = []
    for s in senales:
        cambio_en_sigmas = None
        if s.get("cambio_en_sigmas") is not None:
            cambio_en_sigmas = Cifra(
                valor=float(s["cambio_en_sigmas"]),
                procedencia=ProcedenciaAPI(
                    fuente=s["serie"], referencia=s["serie"], fecha_dato=None, obtenido=None, metodo="calculado"
                ),
            )
        salida.append(
            SenalAPI(
                id=s["id"],
                tesis_id=s["tesis_id"],
                corrida_id=s["corrida_id"],
                codigo=s["codigo"],
                serie=s["serie"],
                condicion=s["condicion"],
                magnitud=s["magnitud"],
                escenario=s["escenario"],
                descripcion=s["descripcion"],
                vence=s["vence"],
                resultado=s["resultado"] or "pendiente",
                cambio_en_sigmas=cambio_en_sigmas,
            )
        )
    return salida


@router.get("/api/v1/observatorio/aciertos", response_model=TableroAciertosAPI)
def leer_aciertos() -> TableroAciertosAPI:
    repo = deps.abrir_repositorio()
    try:
        cfg = cargar_observatorio()
        evaluaciones = deps.observatorio_repo.listar_evaluaciones_con_senal(repo.conexion)
    finally:
        repo.cerrar()
    tablero = tablero_aciertos(evaluaciones, observaciones_minimas=cfg.seguimiento.observaciones_minimas)
    return TableroAciertosAPI(
        pocas_observaciones=tablero["pocas_observaciones"],
        total_evaluadas=tablero["total_evaluadas"],
        cumplidas=tablero["cumplidas"],
        por_escenario={k: EscenarioAciertosAPI(**v) for k, v in (tablero.get("por_escenario") or {}).items()},
        escenario_mas_parecido=tablero["escenario_mas_parecido"],
    )


def _fuente_a_api(f: Any, salud: dict[str, dict]) -> FuenteAPI:
    s = salud.get(f.id)
    return FuenteAPI(
        id=f.id,
        nombre=f.nombre,
        tipo=f.tipo,
        url=f.url,
        ambito=f.ambito,
        idioma=f.idioma,
        oficial=f.oficial,
        activa=f.activa,
        propia=f.propia,
        salud=SaludFuenteAPI(
            ultimo_ok=s["momento"] if s and s.get("ok") else None,
            ultimo_error=s["momento"] if s and not s.get("ok") else None,
            detalle=(str(s["detalle"])[:240] if s and s.get("detalle") else None),
        )
        if s
        else None,
    )


@router.get("/api/v1/observatorio/fuentes", response_model=list[FuenteAPI])
def listar_fuentes() -> list[FuenteAPI]:
    repo = deps.abrir_repositorio()
    try:
        salud = deps.observatorio_repo.salud_reciente_noticias(repo.conexion)
    finally:
        repo.cerrar()
    catalogo = cargar_fuentes_noticias()
    return [_fuente_a_api(f, salud) for f in catalogo.fuentes]


@router.patch("/api/v1/observatorio/fuentes/{fuente_id}", response_model=FuenteAPI)
def activar_fuente_ruta(fuente_id: str, pedido: FuentePatchPedido) -> FuenteAPI:
    catalogo = cargar_fuentes_noticias()
    objetivo = next((f for f in catalogo.fuentes if f.id == fuente_id), None)
    if objetivo is None:
        raise ErrorAPI("no_encontrado", 404, "Fuente desconocida", f"No existe la fuente '{fuente_id}'.")
    if (objetivo.url is None or objetivo.url_verificada is None) and pedido.activa:
        raise ErrorAPI(
            "observatorio_fuente_sin_url",
            409,
            "Sin dirección verificada",
            "Esta fuente no tiene una dirección verificada todavía.",
        )
    actualizada = activar_fuente_usuario(fuente_id, pedido.activa)
    repo = deps.abrir_repositorio()
    try:
        salud = deps.observatorio_repo.salud_reciente_noticias(repo.conexion)
    finally:
        repo.cerrar()
    return _fuente_a_api(actualizada, salud)


def _id_fuente_propia(url: str) -> str:
    """`propia_<host>_<huella de la dirección completa>`: distintas direcciones del mismo sitio no chocan."""
    host = deps.host_de_url(url).replace(".", "_").replace("-", "_")
    huella = hashlib.sha256(url.strip().encode("utf-8")).hexdigest()[:8]
    return f"propia_{host[:23]}_{huella}"


def _candidatos_api(candidatos: Any) -> list[CandidatoProblema]:
    return [CandidatoProblema(url=str(c.url), titulo=str(c.titulo)) for c in candidatos or ()]


@router.post("/api/v1/observatorio/fuentes", status_code=201, response_model=FuenteAPI)
def agregar_fuente_ruta(pedido: FuentePostPedido) -> FuenteAPI:
    """Agrega una fuente propia: la dirección se lee antes y solo se guarda si es un feed RSS o Atom."""
    id_fuente = _id_fuente_propia(pedido.url)
    if any(f.id == id_fuente for f in cargar_fuentes_noticias().fuentes):
        raise ErrorAPI(
            "observatorio_fuente_invalida", 422, "Fuente repetida", "Esa dirección ya está en la lista de fuentes."
        )
    try:
        nueva = agregar_fuente_usuario(
            id_fuente=id_fuente,
            nombre=pedido.nombre,
            url=pedido.url,
            ambito=pedido.ambito,
            idioma=pedido.idioma,
            validar_url=deps.validar_url_publica_https,
            host_de_url=deps.host_de_url,
            sondear_feed=deps.sondear_feed,
        )
    except FuenteNoEsFeed as exc:
        raise ErrorAPI(
            "observatorio_fuente_no_es_feed",
            422,
            "Esa dirección no es un feed",
            exc.motivo,
            candidatos=_candidatos_api(exc.candidatos),
        ) from exc
    except FuenteNoLegible as exc:
        raise ErrorAPI("observatorio_fuente_no_legible", 422, "No se pudo leer la dirección", exc.motivo) from exc
    except ErrorConfiguracion as exc:
        raise ErrorAPI(
            "observatorio_fuente_invalida",
            422,
            "Dirección inválida",
            "Esa dirección no es un RSS público válido (tiene que ser https y de un sitio público).",
        ) from exc
    return _fuente_a_api(nueva, {})


@router.post("/api/v1/observatorio/fuentes/{fuente_id}/probar", response_model=PruebaFuenteAPI)
def probar_fuente_ruta(fuente_id: str) -> PruebaFuenteAPI:
    """«Probar ahora»: corre el sondeo de la fuente, registra el resultado en su salud y lo devuelve (siempre 200)."""
    objetivo = next((f for f in cargar_fuentes_noticias().fuentes if f.id == fuente_id), None)
    if objetivo is None:
        raise ErrorAPI("no_encontrado", 404, "Fuente desconocida", f"No existe la fuente '{fuente_id}'.")
    if objetivo.url is None:
        raise ErrorAPI(
            "observatorio_fuente_sin_url",
            409,
            "Sin dirección verificada",
            "Esta fuente no tiene una dirección verificada todavía.",
        )
    t0 = time.monotonic()
    res = deps.sondear_fuente_noticias(objetivo)
    duracion_ms = int((time.monotonic() - t0) * 1000)
    if res.es_feed and objetivo.propia and objetivo.url_verificada is None:
        objetivo = marcar_fuente_verificada(fuente_id)
    detalle = f"Prueba manual: {res.items} ítems." if res.es_feed else str(res.motivo or "No se pudo leer.")[:240]
    repo = deps.abrir_repositorio()
    try:
        deps.observatorio_repo.registrar_salud_noticia(
            repo.conexion, fuente_id=fuente_id, ok=bool(res.es_feed), duracion_ms=duracion_ms, detalle=detalle
        )
        salud = deps.observatorio_repo.salud_reciente_noticias(repo.conexion)
    finally:
        repo.cerrar()
    return PruebaFuenteAPI(
        fuente=_fuente_a_api(objetivo, salud),
        es_feed=bool(res.es_feed),
        items=int(res.items),
        titulo=res.titulo,
        motivo=None if res.es_feed else res.motivo,
        candidatos=[CandidatoFeedAPI(url=c.url, titulo=c.titulo) for c in res.candidatos],
    )


@router.get("/api/v1/observatorio/ejes", response_model=list[EjeAPI])
def listar_ejes() -> list[EjeAPI]:
    catalogo = cargar_ejes()
    return [EjeAPI(id=e.id, nombre=e.nombre, ambito=e.ambito) for e in catalogo.ejes]


@router.post("/api/v1/observatorio/lectura", status_code=202, response_model=LecturaLanzadaAPI)
def rehacer_lectura(pedido: PedidoLecturaAPI, request: Request) -> LecturaLanzadaAPI:
    """Rehace solo la lectura (lectores, pensador y crítico), sin tocar el resto del informe."""
    repo = deps.abrir_repositorio()
    try:
        corrida_id = pedido.corrida_id
        if corrida_id is None:
            ultima = repo.ultima_corrida()
            corrida_id = int(ultima["corrida"]) if ultima else None
        if corrida_id is None or not repo.leer_corrida(corrida_id):
            raise ErrorAPI("no_encontrado", 404, "Sin corrida", "No hay una corrida sobre la cual leer.")
    finally:
        repo.cerrar()
    est = obtener_estado(request)
    try:
        lanzado = est.gestor.lanzar_lectura(
            int(corrida_id),
            proveedor=pedido.proveedor,
            permitir_respaldo_externo=pedido.permitir_respaldo_externo,
        )
    except CarrilOcupado as exc:
        raise ErrorAPI(
            "carril_ocupado", 409, "Ya hay una tarea de IA en curso", str(exc), trabajo_id=exc.trabajo_id
        ) from exc
    return LecturaLanzadaAPI(trabajo_id=str(lanzado["trabajo_id"]))


@router.post("/api/v1/observatorio/estudio", status_code=202, response_model=LecturaLanzadaAPI)
def hacer_estudio(pedido: PedidoEstudioAPI, request: Request) -> LecturaLanzadaAPI:
    """Hace el estudio económico completo (ocho módulos, jefe y comité) con el motor elegido."""
    est = obtener_estado(request)
    try:
        lanzado = est.gestor.lanzar_estudio(
            proveedor=pedido.proveedor, permitir_respaldo_externo=pedido.permitir_respaldo_externo
        )
    except CarrilOcupado as exc:
        raise ErrorAPI(
            "carril_ocupado", 409, "Ya hay una tarea de IA en curso", str(exc), trabajo_id=exc.trabajo_id
        ) from exc
    return LecturaLanzadaAPI(trabajo_id=str(lanzado["trabajo_id"]))


def _guardado(e: dict[str, Any]) -> EstudioGuardadoAPI:
    return EstudioGuardadoAPI(
        id=int(e["id"]),
        fecha=str(e["fecha"]),
        estado=str(e["estado"]),
        version=str(e["version"]),
        costo_usd=str(e["costo_usd"]),
        creado=str(e["creado"]),
        contenido=e["contenido"],
    )


@router.get("/api/v1/observatorio/estudio", response_model=EstudioVigenteAPI)
def estudio_vigente() -> EstudioVigenteAPI:
    repo = deps.abrir_repositorio()
    try:
        e = repo.leer_estudio_vigente()
    finally:
        repo.cerrar()
    return EstudioVigenteAPI(estudio=_guardado(e) if e else None)


@router.get("/api/v1/observatorio/estudio/historial", response_model=list[EstudioResumenAPI])
def historial_de_estudios() -> list[EstudioResumenAPI]:
    repo = deps.abrir_repositorio()
    try:
        filas = repo.listar_estudios()
    finally:
        repo.cerrar()
    return [EstudioResumenAPI(**f) for f in filas]


@router.get("/api/v1/observatorio/estudio/{estudio_id}", response_model=EstudioGuardadoAPI)
def estudio_por_id(estudio_id: int) -> EstudioGuardadoAPI:
    repo = deps.abrir_repositorio()
    try:
        e = repo.leer_estudio(estudio_id)
    finally:
        repo.cerrar()
    if not e:
        raise ErrorAPI("no_encontrado", 404, "Sin estudio", f"No existe el estudio #{estudio_id}.")
    return _guardado(e)
