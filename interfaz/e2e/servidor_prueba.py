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
    # Asegurar que exista perfil editable en datos_dir
    destino_perfil = datos_dir / "perfil_usuario.json"
    if not destino_perfil.exists():
        destino_perfil.write_text(json.dumps(cargar_perfil(), ensure_ascii=False, indent=2), encoding="utf-8")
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
