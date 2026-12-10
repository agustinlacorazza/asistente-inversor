"""Pruebas de caracterización (golden master) de los 8 grupos de 11_calidad_y_pruebas.md §4 + 16 D-31."""

from __future__ import annotations

import http.client
import json
import os
import shutil
from datetime import date
from pathlib import Path

import pytest
import time_machine
from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.aplicacion import mercado
from inversor.config.carga import config as cargar_config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.informe import textos as informe
from inversor.dominio.planes import calculo as planes
from inversor.dominio.proyecciones import simulacion as proyecciones
from inversor.dominio.renta_fija import flujos as rf_flujos
from inversor.dominio.renta_fija import rendimiento as rf_rendimiento
from inversor.nucleo import rutas

from tests.golden.comparar import comparar, escribir_diferencias, formatear_diferencias

CARPETA_INSTANTANEAS = Path(__file__).parent / "instantaneas"
RELOJ_CONGELADO = "2026-12-08 15:00:00-03:00"
DIFERENCIAS_ACUMULADAS: dict[str, list[dict]] = {}


class ClienteIASimulado:
    """Cliente de IA determinista para congelar el grupo 8 sin red ni gasto."""

    def __init__(self) -> None:
        self.urls: list[str] = []

    def conversar(self, sistema, mensaje, herramienta, esquema, esfuerzo, buscar, ajustes, uso, urls):
        uso["entrada"] += 1200
        uso["salida"] += 250
        if buscar:
            uso["busquedas"] += 1
            urls["https://www.bcra.gob.ar/publicaciones"] = "BCRA"
        entregas = {
            "entregar_informe": {
                "ultimo_mes": "El riesgo país está en {{ar.riesgo.valor}} y el CCL en {{ar.ccl.valor}}.",
                "ultimo_anio": "Año con volatilidad moderada en mercados locales y globales.",
                "claves": ["Nivel estable del dólar CCL."],
                "riesgos": ["Sensibilidad a cambios de tasa internacional."],
                "fuentes": ["https://www.bcra.gob.ar/publicaciones"],
            },
            "proponer": {
                "ajustes": [{"objetivo": "bonos_usd", "delta_pp": 2.0, "motivo": "Mejor spread por duración."}],
                "razonamiento": ["Spread atractivo en bonos cortos."],
                "riesgos": ["Riesgo soberano."],
            },
            "revisar": {"veredicto": "aprobar", "objeciones": []},
            "redactar": {
                "resumen": ["El riesgo país sigue en {{ar.riesgo.valor}} y el S&P 500 en {{mundo.sp500.valor}}."],
                "argentina_mes": "Mes estable con CCL en {{ar.ccl.valor}}.",
                "argentina_anio": "Año con tasas reales positivas.",
                "mundo_mes": "Mercados externos sin sobresaltos.",
                "mundo_anio": "Crecimiento moderado en Estados Unidos.",
                "por_que": ["Mantiene diversificación global y cobertura cambiaria."],
                "que_vigilar": ["Evolución de reservas y brecha."],
            },
            "verificar": {"correcto": True, "problemas": []},
            "explicar": {
                "parrafos": [
                    "El plan moderado acota las caídas extremas con liquidez y letras.",
                    "El plan alto tolera mayor exposición a renta variable.",
                ]
            },
        }
        return entregas[herramienta]


def _normalizar_analisis_ia(analisis: dict | None) -> dict | None:
    if not analisis:
        return None
    copia = json.loads(json.dumps(analisis, ensure_ascii=False))
    for clave in ("creado", "terminado", "trabajo_id"):
        copia.pop(clave, None)
    for sec in copia.get("secciones") or ():
        sec.pop("duracion_ms", None)
    return copia


def _normalizar_corrida(datos: dict) -> dict:
    copia = json.loads(json.dumps(datos, ensure_ascii=False))
    copia.pop("generado", None)
    copia.pop("archivos", None)
    if copia.get("version") == __version__:
        copia["version"] = "0.1.0"
    if "analisis_ia" in copia:
        copia["analisis_ia"] = _normalizar_analisis_ia(copia["analisis_ia"])
    return copia


def _normalizar_api_ultimo(informe_api: dict) -> dict:
    copia = json.loads(json.dumps(informe_api, ensure_ascii=False))
    copia.pop("generado", None)
    if copia.get("version") == __version__:
        copia["version"] = "0.1.0"
    return copia


def _verificar_o_actualizar(request, nombre_archivo: str, actual: object) -> None:
    ruta = CARPETA_INSTANTANEAS / nombre_archivo
    actualizar = bool(request.config.getoption("--actualizar-golden"))
    if actualizar or not ruta.exists():
        previo = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
        if previo is not None:
            diffs = comparar(previo, actual)
            if diffs:
                DIFERENCIAS_ACUMULADAS[nombre_archivo] = diffs
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(actual, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
        if actualizar:
            escribir_diferencias(Path(__file__).parent / "diferencias_golden.md", DIFERENCIAS_ACUMULADAS)
        return
    esperado = json.loads(ruta.read_text(encoding="utf-8"))
    diffs = comparar(esperado, actual)
    assert not diffs, formatear_diferencias(diffs)


@pytest.fixture(scope="module")
def entorno_golden(base_sintetica_ruta, tmp_path_factory):
    """Prepara copia aislada con corrida sin IA, corrida con IA simulada y carpetas de salida limpias."""
    raiz = tmp_path_factory.mktemp("golden-run")
    datos_dir = raiz / "datos"
    informes_dir = raiz / "informes"
    datos_dir.mkdir(parents=True, exist_ok=True)
    informes_dir.mkdir(parents=True, exist_ok=True)
    db_ruta = datos_dir / "inversor.db"
    shutil.copy2(base_sintetica_ruta, db_ruta)

    ant_datos, ant_informes = rutas.DATOS, rutas.INFORMES
    ant_env_d = os.environ.get("INVERSOR_DATOS")
    ant_env_i = os.environ.get("INVERSOR_INFORMES")
    rutas.DATOS = datos_dir
    rutas.INFORMES = informes_dir
    os.environ["INVERSOR_DATOS"] = str(datos_dir)
    os.environ["INVERSOR_INFORMES"] = str(informes_dir)

    try:
        with time_machine.travel(RELOJ_CONGELADO, tick=False):
            repo = deps.abrir_repositorio(db_ruta)
            try:
                corrida_sin_ia = deps.correr_mensual(
                    repo, actualizar_datos=False, ia=False, log=lambda _: None, guardar=True
                )
                md_texto = informe.markdown(corrida_sin_ia)
                html_texto = informe.a_html(md_texto, f"Informe {corrida_sin_ia['fecha']}")
                paquete = repo.leer_paquete()["paquete"]
            finally:
                repo.cerrar()

            # Segunda base separada para la corrida con IA simulada (grupo 8) sin alterar la primera
            db_ia_ruta = raiz / "inversor_ia.db"
            shutil.copy2(base_sintetica_ruta, db_ia_ruta)
            repo_ia = deps.abrir_repositorio(db_ia_ruta)
            try:
                corrida_con_ia = deps.correr_mensual(
                    repo_ia,
                    actualizar_datos=False,
                    ia=True,
                    cliente=ClienteIASimulado(),
                    log=lambda _: None,
                    guardar=True,
                )
            finally:
                repo_ia.cerrar()

            yield {
                "db_ruta": db_ruta,
                "corrida_sin_ia": corrida_sin_ia,
                "corrida_con_ia": corrida_con_ia,
                "md_texto": md_texto,
                "html_texto": html_texto,
                "paquete": paquete,
            }
    finally:
        rutas.DATOS = ant_datos
        rutas.INFORMES = ant_informes
        if ant_env_d is None:
            os.environ.pop("INVERSOR_DATOS", None)
        else:
            os.environ["INVERSOR_DATOS"] = ant_env_d
        if ant_env_i is None:
            os.environ.pop("INVERSOR_INFORMES", None)
        else:
            os.environ["INVERSOR_INFORMES"] = ant_env_i


@pytest.mark.golden
def test_01_corrida_mensual(request, entorno_golden):
    _verificar_o_actualizar(request, "01_corrida_mensual.json", _normalizar_corrida(entorno_golden["corrida_sin_ia"]))


@pytest.mark.golden
def test_02_planes_grilla(request, entorno_golden):
    paquete = entorno_golden["paquete"]
    grilla = []
    for perfil_plan in ("largo", "moderado", "alto"):
        horizontes = (12,) if perfil_plan == "largo" else (3, 6)
        for horizonte in horizontes:
            tope_def = paquete["topes"][perfil_plan][str(horizonte)]["defecto"]
            tope_max = paquete["topes"][perfil_plan][str(horizonte)]["maximo"]
            topes_a_probar = (
                [("defecto", None)]
                if tope_def is None
                else [("defecto", tope_def), ("ajustado", max(0.01, round(min(tope_max, tope_def * 0.8), 4)))]
            )
            for etiqueta_tope, tope in topes_a_probar:
                for monto in (100_000, 500_000, 50_000_000):
                    res = planes.calcular(paquete, perfil_plan, horizonte, monto, tope=tope)
                    grilla.append(
                        {
                            "plan": perfil_plan,
                            "horizonte": horizonte,
                            "tope_tipo": etiqueta_tope,
                            "monto": monto,
                            "resultado": res,
                        }
                    )
    _verificar_o_actualizar(request, "02_planes_grilla.json", {"paquete": paquete, "grilla": grilla})


@pytest.mark.golden
def test_03_proyecciones_estres(request, entorno_golden):
    with time_machine.travel(RELOJ_CONGELADO, tick=False):
        repo = deps.abrir_repositorio(entorno_golden["db_ruta"])
        try:
            perfil = cargar_perfil()
            historia = mercado.retornos_mensuales(repo, perfil)
            supuestos = entorno_golden["corrida_sin_ia"]["supuestos"]
            repartos = [
                ("conservador", {"mercado_amplio": 25, "refugio": 10, "bonos_usd": 45, "pesos": 20}),
                (
                    "moderado",
                    {
                        "mercado_amplio": 35,
                        "tecnologia_ia": 10,
                        "energia": 5,
                        "refugio": 5,
                        "bonos_usd": 30,
                        "pesos": 15,
                    },
                ),
                ("agresivo", {"mercado_amplio": 50, "tecnologia_ia": 25, "energia": 10, "refugio": 5, "bonos_usd": 10}),
            ]
            salida = []
            for nombre, pesos in repartos:
                salida.append(
                    {
                        "nombre": nombre,
                        "simular": proyecciones.simular(
                            historia, supuestos, pesos, aporte=300.0, inicial=5000.0, anios=10, caminos=500, semilla=7
                        ),
                        "estres": proyecciones.estres(historia, perfil, pesos),
                    }
                )
        finally:
            repo.cerrar()
    _verificar_o_actualizar(request, "03_proyecciones_estres.json", salida)


@pytest.mark.golden
def test_04_backtest(request, entorno_golden):
    with time_machine.travel(RELOJ_CONGELADO, tick=False):
        repo = deps.abrir_repositorio(entorno_golden["db_ruta"])
        try:
            resultado = mercado.backtest_correr(repo, cargar_perfil())
        finally:
            repo.cerrar()
    _verificar_o_actualizar(request, "04_backtest.json", resultado)


@pytest.mark.golden
def test_05_renta_fija(request, entorno_golden):
    datos_bonos = cargar_config("bonos")
    precios = entorno_golden["corrida_sin_ia"]["bonos"]
    por_ticker = {b["ticker"]: b["precio"] for b in precios}
    fechas = (date(2026, 12, 8), date(2026, 6, 8), date(2025, 12, 8))
    salida = {}
    for dia in fechas:
        liq = rf_flujos.liquidacion(dia, datos_bonos["feriados_fijos"])
        fila_dia = {}
        for ticker in sorted(datos_bonos["bonos"]):
            precio = por_ticker[ticker]
            fila_dia[ticker] = rf_rendimiento.analizar(ticker, precio, liq, datos_bonos)
        salida[dia.isoformat()] = {"liquidacion": liq.isoformat(), "bonos": fila_dia}
    _verificar_o_actualizar(request, "05_renta_fija.json", salida)


@pytest.mark.golden
def test_06_informes_texto(request, entorno_golden):
    actual = {
        "markdown": entorno_golden["md_texto"],
        "html": entorno_golden["html_texto"],
    }
    _verificar_o_actualizar(request, "06_informes_texto.json", actual)


@pytest.mark.golden
def test_07_api_actual(request, entorno_golden):
    with time_machine.travel(RELOJ_CONGELADO, tick=False):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            con = http.client.HTTPConnection("127.0.0.1", puerto, timeout=15)
            con.request(
                "POST",
                "/api/v1/sesion",
                json.dumps({"k": srv.secreto_arranque}).encode("utf-8"),
                {"Host": f"127.0.0.1:{puerto}", "Content-Type": "application/json", "X-Inversor": "1"},
            )
            r_ses = con.getresponse()
            r_ses.read()
            assert r_ses.status == 204
            cookie = (r_ses.getheader("Set-Cookie") or "").split(";", 1)[0]
            con.close()

            respuestas = {}
            for nombre, ruta in (("ultimo", "/api/v1/informes/ultimo"), ("paquete", "/api/v1/planes/paquete")):
                con = http.client.HTTPConnection("127.0.0.1", puerto, timeout=15)
                con.request("GET", ruta, headers={"Host": f"127.0.0.1:{puerto}", "Cookie": cookie})
                r = con.getresponse()
                cuerpo = json.loads(r.read().decode("utf-8"))
                con.close()
                assert r.status == 200
                respuestas[nombre] = _normalizar_api_ultimo(cuerpo) if nombre == "ultimo" else cuerpo
        finally:
            srv.apagar()
    _verificar_o_actualizar(request, "07_api_actual.json", respuestas)


@pytest.mark.golden
def test_08_corrida_ia_simulada(request, entorno_golden):
    _verificar_o_actualizar(
        request, "08_corrida_ia_simulada.json", _normalizar_corrida(entorno_golden["corrida_con_ia"])
    )


@pytest.mark.golden
def test_09_observatorio(request, tmp_path):
    """Grupo golden `observatorio`: feeds inventados y orden de inserción inverso -> misma huella (`15/05` §6)."""
    import hashlib
    from datetime import datetime, timedelta, timezone

    from inversor.adaptadores.base import observatorio_repo
    from inversor.config.carga import cargar_ejes
    from inversor.dominio.observatorio.clasificacion import clasificar, version_clasificador
    from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
    from inversor.nucleo.fechas import ZONA

    ejes = cargar_ejes()
    ver_c = version_clasificador(ejes.ejes)
    t_ref = datetime(2026, 12, 8, 12, 0, tzinfo=ZONA)
    docs_seed = [
        DocumentoNormalizado(
            fuente="bcra_comunicaciones_a",
            origen="pagina_oficial",
            url="https://oficial.test/c1",
            url_segura=True,
            huella_url=hashlib.sha256(b"https://oficial.test/c1").hexdigest(),
            titulo="ejemplo inventado bcra tasa badlar y reservas internacionales",
            resumen="Comunicado monetario oficial sobre tasa badlar y politica monetaria.",
            texto="Texto completo oficial inventado sobre encajes, tasa badlar y reservas del BCRA.",
            idioma="es",
            ambito="nacional",
            oficial=True,
            publicado=t_ref - timedelta(days=1),
            marcas=(),
            huella_contenido=construir_huella_contenido(
                "ejemplo inventado bcra tasa badlar y reservas internacionales",
                "Comunicado monetario oficial sobre tasa badlar y politica monetaria.",
                "Texto completo oficial inventado sobre encajes, tasa badlar y reservas del BCRA.",
            ),
        ),
        DocumentoNormalizado(
            fuente="fed_prensa",
            origen="feed",
            url="https://fed.test/f1",
            url_segura=True,
            huella_url=hashlib.sha256(b"https://fed.test/f1").hexdigest(),
            titulo="ejemplo inventado reserva federal fomc federal reserve inflation",
            resumen="FOMC statement on federal funds rate and inflation outlook.",
            texto="Full official FOMC release invented on treasury yields and rate policy.",
            idioma="en",
            ambito="internacional",
            oficial=True,
            publicado=t_ref - timedelta(days=2),
            marcas=(),
            huella_contenido=construir_huella_contenido(
                "ejemplo inventado reserva federal fomc federal reserve inflation",
                "FOMC statement on federal funds rate and inflation outlook.",
                "Full official FOMC release invented on treasury yields and rate policy.",
            ),
        ),
        DocumentoNormalizado(
            fuente="eia",
            origen="feed",
            url="https://eia.test/e1",
            url_segura=True,
            huella_url=hashlib.sha256(b"https://eia.test/e1").hexdigest(),
            titulo="ejemplo inventado petroleo brent wti opep energia",
            resumen="Oil and crude inventories update affecting WTI and Brent.",
            texto=None,
            idioma="en",
            ambito="internacional",
            oficial=True,
            publicado=t_ref - timedelta(hours=12),
            marcas=(),
            huella_contenido=construir_huella_contenido(
                "ejemplo inventado petroleo brent wti opep energia",
                "Oil and crude inventories update affecting WTI and Brent.",
                None,
            ),
        ),
    ]
    universo = cargar_config("universo")
    bonos = cargar_config("bonos")

    def _correr_con_orden(nombre_db: str, lista_docs: list[DocumentoNormalizado]) -> dict:
        repo = deps.abrir_repositorio(tmp_path / nombre_db)
        try:
            pares = [
                (
                    d,
                    clasificar(d, ejes.ejes, universo=universo, bonos=bonos),
                )
                for d in lista_docs
            ]
            observatorio_repo.guardar_lote_fuente(
                repo.conexion,
                pares,
                version_clasificador=ver_c,
                obtenido_iso="2026-12-08T15:00:00+00:00",
            )
            with time_machine.travel(RELOJ_CONGELADO, tick=False):
                hasta = datetime(2026, 12, 8, 18, 0, tzinfo=timezone.utc)
                return deps.preparar_dossier_ahora(
                    repo,
                    corrida_id=None,
                    perfil="normal",
                    desde_dt=hasta - timedelta(days=30),
                    hasta_dt=hasta,
                    guardar=True,
                )
        finally:
            repo.cerrar()

    d_directo = _correr_con_orden("obs_a.db", docs_seed)
    d_inverso = _correr_con_orden("obs_b.db", list(reversed(docs_seed)))
    assert d_directo["huella"] == d_inverso["huella"]
    d_norm = dict(d_directo)
    d_norm.pop("id", None)
    _verificar_o_actualizar(request, "09_observatorio.json", d_norm)
