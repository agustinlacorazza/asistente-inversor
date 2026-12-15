"""Pruebas e2e de conexión real entre Observatorio, SQLite en disco, grafo IA y API (`15/04`)."""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from inversor.adaptadores.base import RepositorioSQLite, observatorio_repo
from inversor.api import dependencias as deps
from inversor.api.esquemas.informes import a_fecha_segura, analisis_a_api
from inversor.aplicacion import analisis_ia, evaluacion_ia
from inversor.aplicacion.modelos_ia import Nivel, PedidoLLM, RespuestaLLM, TipoTarea, Uso
from inversor.config.carga import cargar_ejes
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.observatorio.clasificacion import clasificar, version_clasificador
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.nucleo import rutas
from inversor.nucleo.fechas import ZONA


def _doc_ejemplo(
    url: str,
    *,
    titulo: str,
    resumen: str,
    texto: str,
    fuente: str = "bcra_comunicaciones_a",
    oficial: bool = True,
    dias_atras: int = 1,
) -> DocumentoNormalizado:
    pub = datetime(2026, 12, 8, 12, 0, tzinfo=ZONA) - timedelta(days=dias_atras)
    return DocumentoNormalizado(
        fuente=fuente,
        origen="feed",
        url=url,
        url_segura=True,
        huella_url=hashlib.sha256(url.encode("utf-8")).hexdigest(),
        titulo=titulo,
        resumen=resumen,
        texto=texto,
        idioma="es",
        ambito="nacional",
        oficial=oficial,
        publicado=pub,
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, resumen, texto),
    )


class _PasarelaObservatorioCompleta:
    id = "gemini"
    proveedor_id = "gemini"

    def __init__(self) -> None:
        self.pedidos: list[PedidoLLM] = []
        self._lock = threading.Lock()

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        with self._lock:
            self.pedidos.append(pedido)
        h = pedido.herramienta or ""
        t = pedido.tarea

        if t == TipoTarea.LECTOR_NOTICIAS:
            cuerpo = pedido.mensajes[-1].texto
            sist = pedido.mensajes[0].texto
            # Extraemos el primer tag D... y devolvemos una cita que SOLO está en resumen/texto (no en el título).
            doc_id = "D0"
            if 'id="' in cuerpo:
                doc_id = cuerpo.split('id="', 1)[1].split('"', 1)[0]
            eje_txt = "AR-MON"
            if "encajes bancarios" in cuerpo:
                datos: dict[str, Any] = {
                    "eje": eje_txt,
                    "sin_novedades": False,
                    "hechos": [
                        {
                            "afirmacion": "ejemplo inventado: el BCRA redujo los encajes bancarios al 15% desde enero.",
                            "tipo": "dato_oficial",
                            "actores": ["BCRA"],
                            "efecto": {"direccion": "positivo", "sobre": "AR-MON"},
                            "confianza": "alta",
                            "citas": [
                                {
                                    "doc": doc_id,
                                    "texto": "redujo los encajes bancarios al 15% desde enero",
                                }
                            ],
                        }
                    ],
                }
            else:
                eje_otro = "AR-ACT"
                for cand in ("AR-MON", "AR-INF", "AR-FIS", "AR-EXT", "AR-POL", "AR-DEU", "AR-ACT", "AR-REG"):
                    if cand.lower() in sist.lower():
                        eje_otro = cand
                        break
                datos = {"eje": eje_otro, "sin_novedades": True, "hechos": []}
        elif h == "entregar_tesis":
            datos = {
                "panorama": {
                    "nacional": "Panorama local con [[AR-MON.1]] y riesgo país en {{ar.riesgo.valor}}.",
                    "internacional": "Mercado externo estable.",
                },
                "ejes": [
                    {
                        "eje": "AR-MON",
                        "estado": "mejora",
                        "conviccion": "alta",
                        "lectura": "Baja de encajes según [[AR-MON.1]].",
                        "a_favor": ["Liquidez mejora con [[AR-MON.1]]."],
                        "en_contra": ["Vigilar riesgo país en {{ar.riesgo.valor}}."],
                        "cambiaria_mi_vision": "Suba de encajes.",
                    },
                    {
                        "eje": "AR-INF",
                        "estado": "estable",
                        "conviccion": "media",
                        "lectura": "Desinflación gradual.",
                        "a_favor": ["Nivel actual en {{ar.ccl.valor}}."],
                        "en_contra": ["Inercia de servicios en {{ar.riesgo.valor}}."],
                        "cambiaria_mi_vision": "Aceleración mensual.",
                    },
                    {
                        "eje": "GL-TAS",
                        "estado": "estable",
                        "conviccion": "media",
                        "lectura": "Tasas sin cambios inmediatos.",
                        "a_favor": ["Rendimiento en {{mundo.tesoro10.valor}}."],
                        "en_contra": ["Presión inflacionaria global en {{mundo.sp500.valor}}."],
                        "cambiaria_mi_vision": "Recortes rápidos.",
                    },
                ],
                "escenarios": [
                    {
                        "nombre": "base",
                        "verosimilitud": "mas_probable",
                        "narrativa": "Estabilidad cambiaria con riesgo en {{ar.riesgo.valor}}.",
                        "disparadores": ["Continuidad monetaria."],
                        "implicancias": [
                            {"clase": "bonos_usd", "efecto": "favorece", "por_que": "Compresión de spread."}
                        ],
                    },
                    {
                        "nombre": "favorable",
                        "verosimilitud": "posible",
                        "narrativa": "Compresión rápida de spreads.",
                        "disparadores": ["Ingreso de divisas."],
                        "implicancias": [{"clase": "bonos_usd", "efecto": "favorece", "por_que": "Flujo sostenido."}],
                    },
                    {
                        "nombre": "adverso",
                        "verosimilitud": "poco_probable",
                        "narrativa": "Tensión financiera externa.",
                        "disparadores": ["Salida de capitales."],
                        "implicancias": [{"clase": "bonos_usd", "efecto": "perjudica", "por_que": "Mayor riesgo."}],
                    },
                ],
                "senales": [
                    {
                        "serie": "ar.riesgo",
                        "condicion": "baja",
                        "magnitud": "moderada",
                        "plazo_dias": 30,
                        "escenario": "base",
                        "descripcion": "Compresión de riesgo país.",
                    },
                    {
                        "serie": "ar.ccl",
                        "condicion": "sube",
                        "magnitud": "leve",
                        "plazo_dias": 90,
                        "escenario": "adverso",
                        "descripcion": "Presión cambiaria externa.",
                    },
                    {
                        "serie": "mundo.tesoro10",
                        "condicion": "baja",
                        "magnitud": "leve",
                        "plazo_dias": 60,
                        "escenario": "favorable",
                        "descripcion": "Relajamiento de tasas largas.",
                    },
                ],
                "cambios_vs_anterior": [],
                "incertidumbres": ["Liquidez estacional."],
                "autocritica": "Primera lectura del período.",
            }
        elif h == "revisar_tesis":
            datos = {"veredicto": "aprobar", "observaciones": []}
        elif h == "entregar_informe":
            datos = {
                "ultimo_mes": "El riesgo país está en {{ar.riesgo.valor}}.",
                "ultimo_anio": "Año estable con CCL en {{ar.ccl.valor}}.",
                "claves": ["Liquidez bancaria ordenada."],
                "riesgos": ["Volatilidad internacional."],
                "fuentes": [],
            }
        elif h == "proponer":
            datos = {
                "ajustes": [
                    {
                        "objetivo": "bonos_usd",
                        "delta_pp": 2.0,
                        "motivo": "Apoyo monetario observado en [[AR-MON.1]].",
                    }
                ],
                "razonamiento": ["Mayor liquidez respalda la deuda corta según [[AR-MON.1]]."],
                "riesgos": ["Riesgo global."],
            }
        elif h == "revisar":
            datos = {"veredicto": "aprobar", "objeciones": []}
        elif h == "verificar":
            datos = {"correcto": True, "problemas": []}
        elif h == "explicar":
            datos = {"parrafos": ["El plan moderado acota pérdidas."]}
        elif h == "redactar_resumen":
            datos = {
                "resumen": ["El mercado sigue estable con [[AR-MON.1]] y riesgo en {{ar.riesgo.valor}}."],
                "por_que": ["Mantiene diversificación prudente."],
            }
        elif h == "redactar_region":
            datos = {"mes": "Mes estable con {{ar.ccl.valor}}.", "anio": "Año moderado."}
        elif h == "redactar_vigilar":
            datos = {"que_vigilar": ["Seguir encajes y riesgo país {{ar.riesgo.valor}}."]}
        elif h == "redactar_costos":
            datos = {"parrafos": ["Costos dentro de lo habitual."]}
        else:
            datos = {}

        return RespuestaLLM(
            datos=datos,
            texto=None,
            uso=Uso(entrada=150, salida=60),
            fuentes={},
            proveedor="gemini",
            modelo="gemini-simulado",
            nivel=Nivel.GRATUITO,
            latencia_ms=5,
        )


def test_conexion_completa_observatorio_en_sqlite_en_archivo(tmp_path: Path):
    """Sin mocks de repo ni DB en memoria: valida thread-safety, citas completas, analistas y API."""
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    repo = RepositorioSQLite.abrir(bd)
    try:
        datos = dict(evaluacion_ia.casos_evaluacion_fijos()[0])
        datos["fecha"] = "2026-12-08"
        datos["estado"] = "ok"
        datos["planes"] = {
            "avisos": [],
            "validacion": {"estado": "ok"},
            "planes": [
                {
                    "perfil": "moderado",
                    "horizonte": 3,
                    "esperado": 0.04,
                    "p10": -0.02,
                    "p90": 0.11,
                    "cvar": -0.05,
                    "tope": 0.06,
                    "prob_perdida": 0.25,
                    "clases": {"mercado_amplio": 40, "bonos_usd": 60},
                }
            ],
        }
        corrida_id = repo.guardar_corrida(datos, [])

        # Insertamos un documento cuya cita clave está en resumen/texto (no en título),
        # después de guardar la corrida.
        ejes = cargar_ejes()
        doc = _doc_ejemplo(
            "https://www.bcra.gob.ar/comunicado-ejemplo-1",
            titulo="ejemplo inventado: comunicado monetario de diciembre del bcra",
            resumen="El directorio aprobó cambios de política monetaria para tasas y encajes.",
            texto="En la reunión semanal se redujo los encajes bancarios al 15% desde enero para sostener reservas.",
        )
        clasif = clasificar(doc, ejes.ejes, ejes_sugeridos=["AR-MON"])
        observatorio_repo.guardar_lote_fuente(
            repo.conexion,
            [(doc, clasif)],
            version_clasificador=version_clasificador(ejes.ejes),
            obtenido_iso="2026-12-08T14:00:00+00:00",
        )
        observatorio_repo.registrar_salud_noticia(
            repo.conexion,
            fuente_id="bcra_comunicaciones_a",
            ok=True,
            duracion_ms=10,
            detalle="1 ítem",
            momento="2026-12-08T14:00:00+00:00",
        )

        pasarela = _PasarelaObservatorioCompleta()
        perfil = cargar_perfil()

        # No había dossier previo para corrida_id: debe armarlo solo y no crashear SQLite entre hilos.
        resultado = analisis_ia.ejecutar(
            repo,
            corrida_id,
            datos,
            perfil,
            pasarela,
            repo_obs=observatorio_repo,
            preparar_dossier_fn=deps._preparar_dossiers_de_corrida,
        )

        secciones_por_nombre = {s["seccion"]: s for s in resultado["secciones"]}
        assert secciones_por_nombre["vision"]["estado"] in ("lista", "parcial")
        assert secciones_por_nombre["vision"]["contenido"] is not None
        assert "tesis" in secciones_por_nombre["vision"]["contenido"]

        # Verificar que se persistió la tesis y los hechos reales en BD
        tesis_bd = observatorio_repo.leer_tesis_de_corrida(repo.conexion, corrida_id)
        assert tesis_bd is not None
        hechos_bd = observatorio_repo.listar_hechos_analisis(repo.conexion, resultado["id"])
        assert len(hechos_bd) >= 1
        assert hechos_bd[0]["contenido"]["codigo"] == "AR-MON.1"

        # Verificar que analista_argentina recibió el bloque de hechos verificados del Observatorio
        pedidos_arg = [p for p in pasarela.pedidos if p.tarea == TipoTarea.ANALISTA_ARGENTINA]
        assert len(pedidos_arg) == 1
        assert "Hechos verificados del Observatorio para tu área" in pedidos_arg[0].mensajes[-1].texto
        assert "AR-MON.1" in pedidos_arg[0].mensajes[-1].texto

        # Verificar que el motivo del estratega conservó la nota resuelta ([1]) y NO fue descartado por citas
        propuesta = secciones_por_nombre["propuesta"]["contenido"]
        assert len(propuesta["ajustes"]) == 1
        assert "[1]" in propuesta["ajustes"][0]["motivo"]

        # Verificar que `analisis_a_api` serializa `vision` con su contenido completo
        api_obj = analisis_a_api(resultado, a_fecha_segura(datos["fecha"]))
        sec_vision_api = next(s for s in api_obj.secciones if s.seccion.value == "vision")
        assert sec_vision_api.contenido is not None
        assert hasattr(sec_vision_api.contenido, "tesis")
        assert json.loads(api_obj.model_dump_json())["secciones"]
    finally:
        repo.cerrar()
        rutas.DATOS = ant_datos


def test_citas_prefijo_series_pensador_reintento_vision_y_falla_lectores(tmp_path: Path, caplog):
    import logging

    from inversor.aplicacion import observatorio_ia
    from inversor.dominio.observatorio.citas import verificar_hechos_eje
    from inversor.nucleo.errores import ErrorIA

    datos = dict(evaluacion_ia.casos_evaluacion_fijos()[0])
    datos["fecha"] = "2026-12-08"
    datos["estado"] = "ok"

    # 1. verificar_hechos_eje tolera prefijo sintético "Resumen: " / "Texto: " manteniendo estricto el texto real
    docs_meta = [
        {
            "doc": "D101",
            "fuente": "bcra_comunicaciones_a",
            "oficial": True,
            "fecha": "2026-12-08",
            "titulo": "ejemplo",
            "url": "https://www.bcra.gob.ar/c101",
        }
    ]
    docs_comp = {
        "D101": {
            "titulo": "ejemplo",
            "resumen": "El Directorio fijo la tasa en 35% nominal anual.",
            "texto": "Comunicado oficial: las reservas netas subieron 200 millones.",
        }
    }
    validos, desc = verificar_hechos_eje(
        {
            "eje": "AR-MON",
            "hechos": [
                {
                    "afirmacion": "La tasa quedo en 35% nominal anual.",
                    "tipo": "dato_oficial",
                    "actores": ["BCRA"],
                    "efecto": {"direccion": "neutral", "sobre": "AR-MON"},
                    "citas": [{"doc": "D101", "texto": "Resumen: El Directorio fijo la tasa en 35% nominal anual."}],
                    "confianza": "alta",
                },
                {
                    "afirmacion": "Las reservas subieron 200 millones.",
                    "tipo": "dato_oficial",
                    "actores": ["BCRA"],
                    "efecto": {"direccion": "positivo", "sobre": "AR-EXT"},
                    "citas": [{"doc": "D101", "texto": "Texto: las reservas netas subieron 200 millones"}],
                    "confianza": "alta",
                },
                {
                    "afirmacion": "Cita falsa con prefijo inventado.",
                    "tipo": "rumor",
                    "actores": [],
                    "efecto": {"direccion": "neutral", "sobre": "AR-MON"},
                    "citas": [{"doc": "D101", "texto": "Resumen: texto inexistente en el comunicado real"}],
                    "confianza": "baja",
                },
            ],
            "sin_novedades": False,
        },
        eje="AR-MON",
        docs_del_eje=docs_meta,
        documentos_por_tag=docs_comp,
    )
    assert len(validos) == 2
    assert len(desc) == 1
    assert desc[0]["motivo"] == "cita_inexistente"

    # 3. pensar_sobre_dossier incluye explícitamente las series evaluables en el mensaje al pensador
    pas_ok = _PasarelaObservatorioCompleta()
    res_pens = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=validos,
        foto_compacta="Fecha: 2026-12-08",
        agenda=(),
        tesis_anterior=None,
        series_disponibles={"ar.riesgo", "ar.ccl", "mundo.t10"},
        disponibles={
            "ar.riesgo.valor": ("700", "Riesgo"),
            "ar.ccl.valor": ("1200", "CCL"),
            "mundo.tesoro10.valor": ("4.2%", "T10"),
            "mundo.sp500.valor": ("6000", "SP500"),
        },
        pasarela=pas_ok,
    )
    assert res_pens["estado"] in ("lista", "parcial")
    ped_pens = next(p for p in pas_ok.pedidos if p.tarea == TipoTarea.PENSADOR)
    assert "ar.riesgo" in ped_pens.mensajes[-1].texto
    assert "Series evaluables" in ped_pens.mensajes[-1].texto

    # 4. Cuando los lectores fallan por error del proveedor, vision queda "fallida" y se loguea;
    #    y al reintentar_seccion("vision") se persiste la tesis en SQLite.
    datos_dir = tmp_path / "datos_reintento"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    repo = RepositorioSQLite.abrir(bd)
    try:
        corrida_id = repo.guardar_corrida(datos, [])
        ejes = cargar_ejes()
        doc = _doc_ejemplo(
            "https://www.bcra.gob.ar/comunicado-falla-lectores",
            titulo="ejemplo inventado: comunicado monetario del bcra",
            resumen="El directorio mantuvo encajes bancarios al 15%.",
            texto="Se redujo los encajes bancarios al 15% desde enero.",
        )
        clasif = clasificar(doc, ejes.ejes, ejes_sugeridos=["AR-MON"])
        observatorio_repo.guardar_lote_fuente(
            repo.conexion,
            [(doc, clasif)],
            version_clasificador=version_clasificador(ejes.ejes),
            obtenido_iso="2026-12-08T14:00:00+00:00",
        )

        class _PasFallaLectores(_PasarelaObservatorioCompleta):
            def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
                if pedido.tarea == TipoTarea.LECTOR_NOTICIAS:
                    raise ErrorIA("400 schema invalido en lector")
                return super().generar(pedido)

        with caplog.at_level(logging.INFO, logger="inversor.ia"):
            res_falla = analisis_ia.ejecutar(
                repo,
                corrida_id,
                datos,
                cargar_perfil(),
                _PasFallaLectores(),
                repo_obs=observatorio_repo,
                preparar_dossier_fn=deps._preparar_dossiers_de_corrida,
                log=lambda _: None,
            )
        sec_vis = next(s for s in res_falla["secciones"] if s["seccion"] == "vision")
        assert sec_vis["estado"] == "fallida"
        assert "400 schema invalido" in (sec_vis.get("motivo") or "")
        assert any("400 schema invalido" in r.message for r in caplog.records)

        # Reintento de vision exitoso persiste tesis en SQLite
        assert observatorio_repo.leer_tesis_de_corrida(repo.conexion, corrida_id) is None
        res_reint = analisis_ia.reintentar_seccion(
            repo,
            corrida_id,
            res_falla["version"],
            "vision",
            datos,
            cargar_perfil(),
            _PasarelaObservatorioCompleta(),
            repo_obs=observatorio_repo,
            preparar_dossier_fn=deps._preparar_dossiers_de_corrida,
        )
        sec_vis_ok = next(s for s in res_reint["secciones"] if s["seccion"] == "vision")
        assert sec_vis_ok["estado"] in ("lista", "parcial")
        assert observatorio_repo.leer_tesis_de_corrida(repo.conexion, corrida_id) is not None
    finally:
        repo.cerrar()
        rutas.DATOS = ant_datos
