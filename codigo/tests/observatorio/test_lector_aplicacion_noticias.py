"""Pruebas del caso de uso lector, reparación única, reutilización y aviso de contexto local (E26, `15/05` §5.3)."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from inversor.adaptadores.base import conexion, observatorio_repo
from inversor.aplicacion import observatorio_ia
from inversor.aplicacion.modelos_ia import Nivel, RespuestaLLM, TipoTarea, Uso
from inversor.config import carga
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.dominio.observatorio.dossier import armar_dossier


def _dossier_y_docs(base):
    t0 = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
    titulo = "ejemplo inventado el BCRA ajusto la tasa de referencia al 35%"
    resumen = "El Directorio dispuso una suba al 35% nominal anual para absorber liquidez."
    texto = (
        "Texto completo oficial: la tasa de politica monetaria quedo en 35% y las reservas netas en US$ 2500 millones."
    )
    url = "https://www.bcra.gob.ar/c-2026"
    doc = DocumentoNormalizado(
        fuente="bcra_comunicaciones_a",
        origen="pagina_oficial",
        url=url,
        url_segura=True,
        huella_url=hashlib.sha256(url.encode("utf-8")).hexdigest(),
        titulo=titulo,
        resumen=resumen,
        texto=texto,
        idioma="es",
        ambito="nacional",
        oficial=True,
        publicado=t0 - timedelta(hours=2),
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, resumen, texto),
    )
    ejes = carga.cargar_ejes()
    cfg = carga.cargar_observatorio()
    observatorio_repo.guardar_lote_fuente(
        base,
        [(doc, {"ejes": [{"eje": "AR-MON", "puntaje": 9}], "instrumentos": [], "entidades": ["BCRA"]})],
        version_clasificador="v1",
        obtenido_iso=t0.isoformat(timespec="seconds"),
    )
    vigentes = observatorio_repo.listar_documentos_vigentes(base)
    dos = armar_dossier(
        vigentes,
        ejes=ejes.ejes,
        observatorio_cfg=cfg,
        desde_dt=t0 - timedelta(days=7),
        hasta_dt=t0,
        version_clasificador="v1",
    )
    dos_id = observatorio_repo.guardar_dossier(base, dos, corrida_id=None, ahora_iso=t0.isoformat(timespec="seconds"))
    doc_tag = dos["ejes"]["AR-MON"]["historias"][0]["documentos"][0]["doc"]
    return dos, dos_id, doc_tag, {doc_tag: vigentes[0]}


def _crear_analisis(base, ver: int = 1) -> int:
    cur_c = base.execute(
        "INSERT INTO corridas (fecha, creado, estado, json) VALUES (?,?,?,?)", ("2026-12-08", "t", "ok", "{}")
    )
    cid = int(cur_c.lastrowid)
    cur_a = base.execute(
        "INSERT INTO analisis_ia (corrida_id, version, estado, proveedor, modelo, "
        "huella_foto, huella_config, huella_textos, costo_usd, creado) "
        "VALUES (?,?,?,?,?,?,?,?,?,?)",
        (cid, ver, "completo", "local", "qwen-local", "hf", "hc", "ht", 0.0, "2026-12-08T12:00:00Z"),
    )
    base.commit()
    return int(cur_a.lastrowid)


class PasarelaSimuladaLector:
    def __init__(self, doc_tag: str, *, modo: str = "ok") -> None:
        self.doc_tag = doc_tag
        self.modo = modo
        self.pedidos: list = []

    def generar(self, pedido) -> RespuestaLLM:
        self.pedidos.append(pedido)
        if pedido.tarea == TipoTarea.REPARAR_SALIDA:
            if self.modo == "repara_ok":
                datos = {
                    "eje": "AR-MON",
                    "hechos": [
                        {
                            "afirmacion": "ejemplo inventado el BCRA fijo tasa de referencia en 35%.",
                            "tipo": "dato_oficial",
                            "actores": ["BCRA"],
                            "efecto": {"direccion": "neutral", "sobre": "AR-MON"},
                            "citas": [{"doc": self.doc_tag, "texto": "tasa de politica monetaria quedo en 35%"}],
                            "confianza": "alta",
                        }
                    ],
                    "sin_novedades": False,
                }
                return RespuestaLLM(
                    datos=datos,
                    texto=None,
                    uso=Uso(entrada=100, salida=50),
                    fuentes={},
                    proveedor="local",
                    modelo="qwen-local",
                    nivel=Nivel.LOCAL,
                    latencia_ms=5,
                )
            return RespuestaLLM(
                datos={"mal": "formato"},
                texto=None,
                uso=Uso(entrada=50, salida=10),
                fuentes={},
                proveedor="local",
                modelo="qwen-local",
                nivel=Nivel.LOCAL,
                latencia_ms=5,
            )

        if self.modo in ("repara_ok", "repara_falla"):
            return RespuestaLLM(
                datos={"eje": "AR-MON", "hechos": "NO_ES_LISTA"},
                texto="MAX_TOKENS length truncated" if self.modo == "repara_falla" else None,
                uso=Uso(entrada=200, salida=5),
                fuentes={},
                proveedor="local",
                modelo="qwen-local",
                nivel=Nivel.LOCAL,
                latencia_ms=5,
                costo_usd=Decimal("0"),
            )

        datos = {
            "eje": "AR-MON",
            "hechos": [
                {
                    "afirmacion": "ejemplo inventado las reservas netas se ubican en US$ 2500 millones.",
                    "tipo": "dato_oficial",
                    "actores": ["BCRA"],
                    "efecto": {"direccion": "positivo", "sobre": "AR-MON"},
                    "citas": [{"doc": self.doc_tag, "texto": "reservas netas en US$ 2500 millones"}],
                    "confianza": "alta",
                },
                {
                    "afirmacion": "La inflacion salto al 99% segun rumor falso.",  # cifra sin cita -> descartada
                    "tipo": "rumor",
                    "actores": ["Anonimo"],
                    "efecto": {"direccion": "negativo", "sobre": "AR-MON"},
                    "citas": [{"doc": self.doc_tag, "texto": "suba al 35% nominal anual"}],
                    "confianza": "baja",
                },
            ],
            "sin_novedades": False,
        }
        return RespuestaLLM(
            datos=datos,
            texto=None,
            uso=Uso(entrada=220, salida=90),
            fuentes={},
            proveedor="local",
            modelo="qwen-local",
            nivel=Nivel.LOCAL,
            latencia_ms=10,
            costo_usd=Decimal("0"),
        )


def test_lector_verifica_citas_y_reutiliza_sin_re_llamar_ia(tmp_path: Path):
    base = conexion.abrir(tmp_path / "lect.db")
    try:
        dos, dos_id, doc_tag, docs_tag = _dossier_y_docs(base)
        a1 = _crear_analisis(base, ver=1)
        a2 = _crear_analisis(base, ver=2)
        pas = PasarelaSimuladaLector(doc_tag, modo="ok")

        r1 = observatorio_ia.leer_dossier_con_lectores(
            dos,
            pas,
            base=base,
            repo_obs=observatorio_repo,
            analisis_id=a1,
            dossier_id=dos_id,
            documentos_por_tag=docs_tag,
        )
        assert r1["llamadas"] == 1
        assert r1["reutilizados"] == 0
        assert len(r1["hechos_validos"]) == 1
        assert r1["hechos_validos"][0]["codigo"] == "AR-MON.1"
        assert len(r1["hechos_descartados"]) == 1
        assert r1["hechos_descartados"][0]["motivo"] == "cifra_sin_cita"

        # Segunda corrida el mismo día sin documentos nuevos: 0 nuevas llamadas al modelo
        r2 = observatorio_ia.leer_dossier_con_lectores(
            dos,
            pas,
            base=base,
            repo_obs=observatorio_repo,
            analisis_id=a2,
            dossier_id=dos_id,
            documentos_por_tag=docs_tag,
        )
        assert len(pas.pedidos) == 1  # sin llamadas nuevas
        assert r2["llamadas"] == 0
        assert r2["reutilizados"] == 1
        assert len(r2["hechos_validos"]) == 1
        assert r2["hechos_validos"][0]["codigo"] == "AR-MON.1"
    finally:
        base.close()


def test_lector_repara_una_vez_y_omite_si_vuelve_a_fallar_con_aviso_ollama(tmp_path: Path):
    base = conexion.abrir(tmp_path / "lect_rep.db")
    try:
        dos, dos_id, doc_tag, docs_tag = _dossier_y_docs(base)
        a1 = _crear_analisis(base, ver=1)

        pas_ok = PasarelaSimuladaLector(doc_tag, modo="repara_ok")
        r_ok = observatorio_ia.leer_dossier_con_lectores(
            dos,
            pas_ok,
            base=base,
            repo_obs=observatorio_repo,
            analisis_id=a1,
            dossier_id=dos_id,
            documentos_por_tag=docs_tag,
        )
        assert len(pas_ok.pedidos) == 2
        assert pas_ok.pedidos[1].tarea == TipoTarea.REPARAR_SALIDA
        assert len(r_ok["hechos_validos"]) == 1

        a2 = _crear_analisis(base, ver=2)
        pas_fail = PasarelaSimuladaLector(doc_tag, modo="repara_falla")
        r_fail = observatorio_ia.leer_dossier_con_lectores(
            dos,
            pas_fail,
            base=base,
            repo_obs=observatorio_repo,
            analisis_id=a2,
            dossier_id=dos_id,
            documentos_por_tag=docs_tag,
            reutilizar=False,
        )
        assert len(pas_fail.pedidos) == 2  # exactamente 1 intento + 1 reparar_salida
        assert r_fail["hechos_validos"] == []
        assert any("OLLAMA_CONTEXT_LENGTH" in a or "omitido" in a.lower() for a in r_fail["avisos"])
    finally:
        base.close()
