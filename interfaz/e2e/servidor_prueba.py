"""Servidor aislado en carpeta temporal para pruebas Playwright E9/E10/E11."""

from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
from pathlib import Path

import uvicorn

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "codigo"))
sys.path.insert(0, str(RAIZ / "codigo" / "tests"))


def _puerto_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _sembrar_observatorio(conn, *, corrida_id: int, analisis_id: int) -> None:
    import hashlib

    from inversor.adaptadores.base import observatorio_repo
    from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
    from inversor.nucleo.fechas import ZONA
    from datetime import datetime

    url_doc = "https://www.bcra.gob.ar/comunicado-e2e"
    titulo_doc = "El BCRA compró reservas en el mercado oficial"
    resumen_doc = "El Banco Central informó la compra de reservas internacionales."
    texto_doc = "El Banco Central de la República Argentina adquirió reservas por USD 100 millones en el mercado oficial de cambios."
    doc = DocumentoNormalizado(
        fuente="bcra_comunicaciones_a",
        origen="feed",
        url=url_doc,
        url_segura=True,
        huella_url=hashlib.sha256(url_doc.encode("utf-8")).hexdigest(),
        titulo=titulo_doc,
        resumen=resumen_doc,
        texto=texto_doc,
        idioma="es",
        ambito="nacional",
        oficial=True,
        publicado=datetime(2026, 12, 9, 12, 0, tzinfo=ZONA),
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo_doc, resumen_doc, texto_doc),
    )
    observatorio_repo.guardar_lote_fuente(conn, [(doc, {"ejes": ["dolar"], "instrumentos": []})], version_clasificador="v1")

    dossier_id = observatorio_repo.guardar_dossier(
        conn,
        {
            "perfil": "normal",
            "huella": "e" * 64,
            "desde": "2026-12-01",
            "hasta": "2026-12-10",
            "version_clasificador": "v1",
            "version_dossier": "v1",
            "documentos": 1,
            "fuentes": 1,
        },
        corrida_id=corrida_id,
    )
    [hecho_id] = observatorio_repo.guardar_lote_hechos(
        conn,
        analisis_id=analisis_id,
        dossier_id=dossier_id,
        registros=[
            {
                "eje": "dolar",
                "codigo": "H1",
                "estado": "valido",
                "motivo": None,
                "contenido": {
                    "codigo": "H1",
                    "eje": "dolar",
                    "afirmacion": "El BCRA compró reservas en el mercado oficial.",
                    "tipo": "dato_oficial",
                    "actores": ["BCRA"],
                    "efecto": {"direccion": "positivo", "sobre": "reservas"},
                    "confianza": "alta",
                    "fuentes_distintas": 1,
                    "citas": [
                        {
                            "doc": f"D{doc.huella_url[:10]}",
                            "fuente": "BCRA",
                            "oficial": True,
                            "fecha": "2026-12-09",
                            "titulo": titulo_doc,
                            "url": url_doc,
                            "texto": texto_doc,
                        }
                    ],
                },
                "huella_bloque": "b" * 64,
                "huella_textos": "t" * 64,
                "proveedor": "claude",
                "modelo": "claude-sonnet-5-5",
                "reutilizado_de": None,
            }
        ],
    )
    observatorio_repo.guardar_tesis(
        conn,
        {
            "panorama": {
                "nacional": "El dólar financiero se mantiene estable tras la compra de reservas.",
                "internacional": "Tasas globales sin cambios relevantes.",
            },
            "ejes": [
                {
                    "eje": "dolar",
                    "estado": "mejora",
                    "conviccion": "alta",
                    "lectura": "La compra de reservas del BCRA reduce la presión cambiaria.",
                    "a_favor": ["Compra de reservas confirmada"],
                    "en_contra": [],
                    "cambiaria_mi_vision": "Una corrida cambiaria no anticipada.",
                }
            ],
            "escenarios": [
                {
                    "nombre": "base",
                    "verosimilitud": "mas_probable",
                    "narrativa": "Continúa la acumulación gradual de reservas.",
                    "disparadores": [],
                    "implicancias": [],
                }
            ],
            "senales": [
                {
                    "serie": "ar.dolar_ccl",
                    "condicion": "sube",
                    "magnitud": "moderada",
                    "plazo_dias": 30,
                    "escenario": "adverso",
                    "descripcion": "Salto del dólar CCL por encima de lo esperado.",
                }
            ],
            "incertidumbres": ["Resultado de la próxima licitación de deuda."],
            "autocritica": "La lectura anterior subestimó el ritmo de acumulación de reservas.",
        },
        analisis_id=analisis_id,
        corrida_id=corrida_id,
        dossier_id=dossier_id,
        tesis_anterior_id=None,
        fecha="2026-12-10T00:00:00-03:00",
        estado="lista",
        revision=None,
        quitadas=0,
        proveedor="claude",
        modelo="claude-sonnet-5-5",
        huella="f" * 64,
    )
    _ = hecho_id


def _sembrar_datos(datos_dir: Path) -> None:
    import base_de_prueba
    from inversor.adaptadores.base import RepositorioSQLite, analisis_repo
    from inversor.api import dependencias as deps
    from inversor.config.carga import perfil as cargar_perfil

    db_ruta = datos_dir / "inversor.db"
    conn = base_de_prueba.crear(db_ruta)
    repo = RepositorioSQLite(conn)
    informe = deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None, guardar=True)
    corrida_id = int(informe["corrida"])

    # Guardamos un análisis IA simulado completo con contenido de texto con etiqueta HTML para verificar escape
    analisis = analisis_repo.crear_analisis(
        conn,
        corrida_id,
        proveedor="gemini",
        modelo="gemini-2.5-flash",
        estado="en_curso",
        huella_foto="huella-e2e",
        huella_config="cfg-e2e",
        huella_textos="txt-e2e",
    )
    analisis_id = int(analisis["id"])
    secciones = (
        ("resumen", {"resumen": ["Panorama simulado <script>window.__xss=1</script> estable."], "por_que": ["Límites respetados."]}),
        ("argentina", {"mes": "Dólar y tasas en calma.", "anio": "Inflación desacelerando."}),
        ("mundo", {"mes": "Tasas globales estables.", "anio": "Crecimiento moderado."}),
        ("propuesta", {"ajustes": [], "razonamiento": ["Sin cambios de peso."], "riesgos": ["Volatilidad local."], "veredicto": "aprobar", "objeciones": [], "recortes": []}),
        ("planes", {"parrafos": ["Planes 3 y 6 meses alineados al perfil."]}),
        ("que_vigilar", {"que_vigilar": ["Próxima licitación de letras."]}),
        ("costos", {"parrafos": ["Comisión estimada sin cambios."]}),
    )
    for sec, cont in secciones:
        analisis_repo.registrar_seccion(
            conn,
            analisis_id,
            sec,
            "lista",
            contenido=cont,
            fuentes={"BCRA": "https://www.bcra.gob.ar"},
            proveedor="gemini",
            modelo="gemini-2.5-flash",
            duracion_ms=120,
            tokens_entrada=200,
            tokens_salida=100,
            costo_usd="0.00",
        )
    analisis_repo.cerrar_analisis(conn, analisis_id, estado="completo", costo_usd="0.00")
    _sembrar_observatorio(conn, corrida_id=corrida_id, analisis_id=analisis_id)
    # Asegurar que exista perfil editable en datos_dir
    destino_perfil = datos_dir / "perfil_usuario.json"
    if not destino_perfil.exists():
        destino_perfil.write_text(json.dumps(cargar_perfil(), ensure_ascii=False, indent=2), encoding="utf-8")
    repo.guardar_preferencia("aviso_legal_version", "1")
    if "--con-estudio" in sys.argv:
        from estudio_demo import ESTUDIO

        repo.guardar_estudio(ESTUDIO)
    repo.cerrar()


def _aceptar_aviso_legal(datos_dir: Path) -> None:
    """Deja el aviso legal ya aceptado, para que los e2e no tengan que lidiar con el gate."""
    from inversor.adaptadores.base import RepositorioSQLite

    repo = RepositorioSQLite.abrir(datos_dir / "inversor.db")
    try:
        repo.guardar_preferencia("aviso_legal_version", "1")
    finally:
        repo.cerrar()


def main() -> None:
    sembrar = "--sembrado" in sys.argv
    tmp = tempfile.TemporaryDirectory(prefix="inversor_e2e_", ignore_cleanup_errors=True)
    datos_dir = Path(tmp.name) / "datos"
    informes_dir = Path(tmp.name) / "informes"
    datos_dir.mkdir(parents=True, exist_ok=True)
    informes_dir.mkdir(parents=True, exist_ok=True)

    os.environ["INVERSOR_DATOS"] = str(datos_dir)
    os.environ["INVERSOR_INFORMES"] = str(informes_dir)
    os.environ["INVERSOR_DEPURAR"] = os.environ.get("INVERSOR_DEPURAR", "1")
    os.environ["INVERSOR_SIN_IA_REAL"] = "1"
    os.environ["INVERSOR_FUENTES"] = "simuladas"
    os.environ["INVERSOR_IA"] = "simulada"

    if sembrar:
        _sembrar_datos(datos_dir)
    else:
        _aceptar_aviso_legal(datos_dir)

    from inversor.api.app import crear_app

    puerto = _puerto_libre()
    app = crear_app(puerto=puerto, modo="prueba")
    secreto = app.state.inversor.sesion.nuevo_secreto_arranque()

    payload = {
        "puerto": puerto,
        "urlBase": f"http://127.0.0.1:{puerto}",
        "urlArranque": f"http://127.0.0.1:{puerto}/mes#k={secreto}",
    }
    print(json.dumps(payload), flush=True)
    try:
        uvicorn.run(app, host="127.0.0.1", port=puerto, log_level="warning")
    finally:
        tmp.cleanup()


if __name__ == "__main__":
    main()
