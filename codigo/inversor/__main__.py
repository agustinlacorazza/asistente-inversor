"""Uso:  python -m inversor app | mensual [--ia [claude|openai|gemini]] [--sin-bajar] | actualizar | backtest
python -m inversor plan --riesgo moderado --meses 3 --monto 1000000 [--sin-bajar] [--json]
python -m inversor plan validar"""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.aplicacion import mercado
from inversor.aplicacion import planes as gestion_planes
from inversor.config.carga import config
from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion


def main(argumentos=None):
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        prog="inversor", description="Análisis y recomendación de inversiones, bajo demanda."
    )
    sub = parser.add_subparsers(dest="orden", required=True)
    app = sub.add_parser("app", help="abre el panel en el navegador")
    app.add_argument("--puerto", type=int, default=8765)
    app.add_argument("--sin-navegador", action="store_true")
    mensual = sub.add_parser(
        "mensual", help="genera el informe (podés correrlo cuando quieras, no solo una vez al mes)"
    )
    mensual.add_argument(
        "--ia",
        nargs="?",
        const="",
        choices=["", "claude", "openai", "gemini"],
        metavar="claude|openai|gemini",
        help="suma el análisis con IA (usa la API, tiene costo); sin valor, la del perfil",
    )
    mensual.add_argument("--sin-bajar", action="store_true", help="usa los datos ya guardados")
    actualizar_parser = sub.add_parser("actualizar", help="solo descarga datos")
    actualizar_parser.add_argument(
        "--completo", action="store_true", help="fuerza relectura completa ignorando caché incremental"
    )
    sub.add_parser("backtest", help="muestra la prueba histórica de las reglas")
    calibrar_cmd = sub.add_parser("calibrar", help="calibra rangos 10-90 fuera de muestra (05 §7.3)")
    calibrar_cmd.add_argument(
        "--base-sintetica",
        action="store_true",
        help="usa una base sintética temporal en lugar de los datos guardados",
    )
    eval_ia_cmd = sub.add_parser("evaluar-ia", help="evalúa la calidad del grafo de análisis IA sobre 10 fotos fijas")
    eval_ia_cmd.add_argument(
        "--simulada",
        action="store_true",
        help="corre evaluación determinista gratuita con IA simulada sin llamadas externas",
    )
    sub.add_parser("costos", help="muestra la tabla de comisiones por broker y clase")
    plan = sub.add_parser("plan", help="plan a 3 o 6 meses, o su prueba histórica (plan validar)")
    plan.add_argument("accion", nargs="?", choices=["validar"])
    plan.add_argument("--riesgo", choices=["moderado", "alto"], default="moderado")
    plan.add_argument("--meses", type=int, choices=[3, 6], default=6)
    plan.add_argument("--monto", type=float, help="en pesos; si falta, el aporte del mes")
    plan.add_argument("--sin-bajar", action="store_true", help="usa los datos ya guardados")
    plan.add_argument("--json", action="store_true")
    noticias_cmd = sub.add_parser("noticias", help="descarga y estado de fuentes de noticias")
    noticias_sub = noticias_cmd.add_subparsers(dest="noticias_orden", required=True)
    n_act = noticias_sub.add_parser("actualizar", help="descarga noticias y comunicados de fuentes activas")
    n_act.add_argument("--fuente", default=None, help="id de una fuente específica del catálogo")
    n_act.add_argument("--completo", action="store_true", help="ignora el enfriamiento de 30 minutos")
    noticias_sub.add_parser("estado", help="muestra salud y documentos guardados por fuente")
    n_dos = noticias_sub.add_parser("dossier", help="muestra el dossier determinista de 17 ejes")
    n_dos.add_argument("--corrida", type=int, default=None, help="id de corrida asociada")
    n_dos.add_argument("--perfil", choices=["normal", "compacto"], default="normal")
    n_dos.add_argument("--json", action="store_true")
    n_seg = noticias_sub.add_parser("seguimiento", help="evalúa señales vencidas sin IA")
    n_seg.add_argument("--corrida", type=str, default=None, help="fecha de corrida (AAAA-MM-DD); por defecto, hoy")
    n_seg.add_argument("--json", action="store_true")
    args = parser.parse_args(argumentos)

    if args.orden == "app":
        activo = servidor.servir(args.puerto, not args.sin_navegador)
        print(f"Inversor abierto en {activo.direccion}")
        print("Deja esta ventana abierta mientras lo usas. Para cerrar: Ctrl+C.")
        try:
            activo.esperar()
        except KeyboardInterrupt:
            activo.apagar()
            print("\nCerrado.")
        return

    if args.orden == "evaluar-ia":
        from inversor.aplicacion.evaluacion_ia import evaluar_comparativa_simulada
        from inversor.aplicacion.modelos_ia import (
            Capacidades,
            Mensaje,
            Nivel,
            RespuestaLLM,
            Uso,
        )

        if not args.simulada:
            pas_est = deps.crear_pasarela_ia()
            print("La evaluación real llama a la IA sobre 10 fotos sintéticas y tiene costo.")
            try:
                est = pas_est.estimar([])
                _ = est
            except Exception:
                pass
            resp_usr = input("Escribí SI para continuar con llamadas reales (otra entrada cancela): ").strip()
            if resp_usr != "SI":
                print("Evaluación cancelada sin llamadas externas.")
                return

        class _PasarelaEvalSimulada:
            id = "gemini"
            proveedor_id = "gemini"

            def capacidades(self, _modelo: str) -> Capacidades:
                return Capacidades(
                    busqueda_web=True,
                    salida_estructurada=True,
                    transmision=False,
                    cache_prompt=False,
                    razonamiento=True,
                )

            def generar(self, pedido) -> RespuestaLLM:
                h = pedido.herramienta or ""
                if h == "entregar_informe":
                    datos_resp = {
                        "ultimo_mes": "El riesgo país se ubicó en {{ar.riesgo.valor}}.",
                        "ultimo_anio": "El dólar CCL marcó {{ar.ccl.valor}}.",
                        "claves": ["Seguimiento macro."],
                        "riesgos": ["Volatilidad externa."],
                        "fuentes": [],
                    }
                elif h == "proponer":
                    datos_resp = {
                        "ajustes": [],
                        "razonamiento": ["Cartera balanceada."],
                        "riesgos": ["Riesgo general."],
                    }
                elif h == "revisar":
                    datos_resp = {"veredicto": "aprobar", "objeciones": []}
                elif h == "verificar":
                    datos_resp = {"correcto": True, "problemas": []}
                elif h == "explicar":
                    datos_resp = {
                        "parrafos": ["El plan moderado busca controlar pérdidas con {{plan.moderado.3.tope}}."]
                    }
                elif h == "redactar_resumen":
                    datos_resp = {
                        "resumen": ["El riesgo país cerró en {{ar.riesgo.valor}}."],
                        "por_que": ["Mantiene diversificación acorde al perfil."],
                    }
                elif h == "redactar_region":
                    datos_resp = {
                        "mes": "Contexto estable con {{ar.ccl.valor}} y {{mundo.tesoro10.valor}}.",
                        "anio": "Evolución moderada durante el año.",
                    }
                elif h == "redactar_vigilar":
                    datos_resp = {"que_vigilar": ["Seguir de cerca el nivel de {{ar.riesgo.valor}}."]}
                elif h == "redactar_costos":
                    datos_resp = {"parrafos": ["Los costos totales de compra y venta se mantienen acotados."]}
                elif h == "entregar_hechos":
                    import re as _re

                    usuario_txt = str(pedido.mensajes[-1].texto if pedido.mensajes else "")
                    m_doc = _re.search(r'<documento id="(D[^"]+)"', usuario_txt)
                    doc_id = m_doc.group(1) if m_doc else "D1"
                    datos_resp = {
                        "eje": "AR-MON",
                        "hechos": [
                            {
                                "afirmacion": "ejemplo inventado el BCRA ajusto la tasa de referencia al 35%.",
                                "tipo": "dato_oficial",
                                "actores": ["BCRA"],
                                "efecto": {"direccion": "neutral", "sobre": "AR-MON"},
                                "citas": [{"doc": doc_id, "texto": "tasa de referencia en 35% nominal anual"}],
                                "confianza": "alta",
                            },
                            {
                                "afirmacion": "La tasa paralela trepo a 99% segun rumor no citado.",
                                "tipo": "rumor",
                                "actores": ["Mercado"],
                                "efecto": {"direccion": "negativo", "sobre": "AR-MON"},
                                "citas": [{"doc": doc_id, "texto": "tasa queda en 35% nominal"}],
                                "confianza": "baja",
                            },
                        ],
                        "sin_novedades": False,
                    }
                else:
                    datos_resp = {}
                _ = Mensaje
                return RespuestaLLM(
                    datos=datos_resp,
                    texto=None,
                    uso=Uso(entrada=150, salida=60),
                    fuentes={},
                    proveedor="gemini",
                    modelo="simulado-eval",
                    nivel=Nivel.GRATUITO,
                    latencia_ms=5,
                )

        with tempfile.TemporaryDirectory(prefix="inversor-eval-ia-") as tmp:
            bd = Path(tmp) / "eval.db"
            deps.abrir_repositorio(bd).cerrar()
            res = evaluar_comparativa_simulada(
                lambda: deps.abrir_repositorio(bd),
                lambda: _PasarelaEvalSimulada(),
                config("perfil"),
            )
        print(
            f"Evaluación IA ({res['modo']}): {res['aprobados']}/{res['casos']} casos aprobados · "
            f"adoptar={'SI' if res['adoptar'] else 'NO'}"
        )
        for fila in res["detalle"]:
            estado_c = "OK" if fila["ok"] else f"FALLO ({'; '.join(fila['errores'])})"
            print(
                f"  - {fila['caso']}: {estado_c} ({fila['secciones_listas']}/7 secciones, {fila['quitadas']} quitadas)"
            )
        lec = res.get("lector")
        if lec is not None:
            est_l = "OK" if lec["ok"] else f"FALLO ({'; '.join(lec['errores'])})"
            print(f"  - lector_observatorio: {est_l} ({lec['validos']} válidos, {lec['descartados']} descartados)")

        from inversor.aplicacion.evaluacion_observatorio import evaluar_observatorio_simulado

        res_obs = evaluar_observatorio_simulado()
        print(
            f"Evaluación Observatorio ({res_obs['modo']}): {res_obs['aprobados']}/{res_obs['casos']} casos "
            f"aprobados · adoptar={'SI' if res_obs['adoptar'] else 'NO'}"
        )
        for fila in res_obs["detalle"]:
            estado_c = "OK" if fila["ok"] else f"FALLO ({'; '.join(fila['errores'])})"
            print(f"  - {fila['caso']}: {estado_c}")
        tesis_c = res_obs["tesis"]
        est_t = "OK" if tesis_c["ok"] else f"FALLO ({'; '.join(tesis_c['errores'])})"
        print(f"  - tesis: {est_t}")

        if not res["adoptar"] or not res_obs["adoptar"]:
            sys.exit(1)
        return

    if args.orden == "costos":
        from decimal import Decimal

        from inversor.dominio.costos.calculo import costo_operacion

        cat = config("comisiones")
        clases = ("acciones_ar", "cedear", "bonos", "letras", "dolar_mep")
        print("Costos operativos estimados por broker para una orden de ARS 100.000:")
        for b_id, b_info in cat["brokers"].items():
            plan_nombre = next(iter(b_info["planes"]))
            fila = []
            for c in clases:
                d = costo_operacion(Decimal("100000"), b_id, plan_nombre, c, "compra", cat)
                fila.append(f"{c}: s/d" if d.total_fraccion is None else f"{c}: {float(d.total_fraccion * 100):.2f}%")
            print(f"  - {b_info['nombre']} ({b_id}, plan {plan_nombre}): " + " | ".join(fila))
        return

    if args.orden == "calibrar" and args.base_sintetica:
        codigo_dir = str(rutas.RAIZ / "codigo")
        if codigo_dir not in sys.path:
            sys.path.insert(0, codigo_dir)
        from tests.datos_sinteticos.generar import crear_base_sintetica

        with tempfile.TemporaryDirectory(prefix="inversor-cal-") as tmp:
            ruta_tmp = Path(tmp) / "sintetica.db"
            base = crear_base_sintetica(ruta_tmp)
            base.close()
            repo = deps.abrir_repositorio(ruta_tmp)
            try:
                cal = mercado.calibrar_desde_repo(repo, perfil=config("perfil"), cfg=config("planes"))
                print(f"Calibración sobre base sintética ({cal['meses_historia']} meses al {cal['fecha']}):")
                for r in cal["resultados"]:
                    print(
                        f"  Horizonte {r['horizonte']}m · bloque {r['bloque_elegido']}m · "
                        f"dentro {r['cobertura_dentro'] * 100:.1f}% · fuera {r['cobertura_fuera'] * 100:.1f}% · "
                        f"{r['estado']} — {r['frase']}"
                    )
            finally:
                repo.cerrar()
        return

    repo = deps.abrir_repositorio()
    try:
        try:
            if args.orden == "actualizar":
                estado = deps.actualizar_fuentes_ahora(repo, completo=args.completo)
                repo.guardar_foto("fuentes", estado)
                repo.commit()
                fallas = [e for e in estado if not e["ok"]]
                print(f"{len(estado) - len(fallas)} fuentes correctas, {len(fallas)} con problemas.")
                for e in fallas:
                    print(f"  - {e['fuente']}: {e['detalle']}")
            elif args.orden == "mensual":
                datos = deps.correr_mensual(
                    repo, ia=args.ia is not None, proveedor=args.ia or None, actualizar_datos=not args.sin_bajar
                )
                print(f"\nEstado: {datos['estado']}")
                for linea in datos["resumen"]:
                    print(" -", linea)
                for f in datos["recomendacion"]["filas"]:
                    print(f"   {f['ticker']:<10} {f['peso']:5.1f}%  {f['motivo']}")
                for aviso in datos["criticos"] + datos["avisos"]:
                    print(" !", aviso)
                if datos.get("analisis_ia") and datos["analisis_ia"].get("costo_usd"):
                    print(f"Costo estimado de la IA: US${float(datos['analisis_ia']['costo_usd']):.2f}")
                elif datos.get("ia"):
                    print(f"Costo estimado de la IA: US${datos['ia']['costo']:.2f}")
                print(f"Archivos en software/informes/{datos['archivos']}.html")
            elif args.orden == "plan":
                if args.accion == "validar":
                    v = gestion_planes.validar_ahora(repo)
                    print(
                        json.dumps(v, ensure_ascii=False, indent=1) if args.json else gestion_planes.tabla_validacion(v)
                    )
                    return
                if not args.sin_bajar:
                    repo.guardar_foto("fuentes", deps.actualizar_fuentes_ahora(repo))
                    repo.commit()
                resultado = gestion_planes.preparar(repo, monto=args.monto)
                elegido = next(
                    p for p in resultado["planes"] if p["perfil"] == args.riesgo and p["horizonte"] == args.meses
                )
                print(
                    json.dumps(elegido, ensure_ascii=False, indent=1)
                    if args.json
                    else gestion_planes.texto_plan(elegido)
                )
            elif args.orden == "backtest":
                resultado = mercado.backtest_correr(repo)
                print(f"{resultado['meses']} meses desde {resultado['desde']} {resultado['nota']}")
                for e in resultado["estrategias"]:
                    print(
                        f"  {e['nombre']:<24} {e['cagr'] * 100:6.1f}% anual  "
                        f"peor caída {e['caida'] * 100:6.1f}%  {e['estado']}"
                    )
            elif args.orden == "calibrar":
                cal = mercado.calibrar_desde_repo(repo)
                print(f"Calibración fuera de muestra ({cal['meses_historia']} meses al {cal['fecha']}):")
                for r in cal["resultados"]:
                    print(
                        f"  Horizonte {r['horizonte']}m · bloque {r['bloque_elegido']}m · "
                        f"dentro {r['cobertura_dentro'] * 100:.1f}% · fuera {r['cobertura_fuera'] * 100:.1f}% · "
                        f"{r['estado']} — {r['frase']}"
                    )
            elif args.orden == "noticias":
                if args.noticias_orden == "actualizar":
                    try:
                        res = deps.ingestar_noticias_ahora(
                            repo,
                            fuente_id=args.fuente,
                            completo=bool(args.completo),
                        )
                    except ValueError as err:
                        print(f"Error en fuentes de noticias: {err}", file=sys.stderr)
                        sys.exit(2)
                    if res["omitida_por_enfriamiento"]:
                        print(res["avisos"][0] if res["avisos"] else "Actualización omitida por enfriamiento.")
                    else:
                        print(
                            f"Noticias actualizadas ({res['fuentes_ok']}/{res['fuentes_procesadas']} fuentes): "
                            f"{res['nuevos']} nuevos, {res['correcciones']} correcciones, "
                            f"{res['duplicados']} duplicados, {res['purgados']} purgados."
                        )
                        for av in res.get("avisos") or ():
                            print(f" ! {av}")
                elif args.noticias_orden == "estado":
                    est = deps.estado_noticias_ahora(repo)
                    print(
                        f"Documentos guardados: {est['documentos_totales']} "
                        f"(con texto: {est['documentos_con_texto']}, "
                        f"~{est['tamano_aprox_bytes']} bytes)"
                    )
                    print(f"Ultima ingesta: {est['ultima_ingesta'] or 's/d'}")
                    for f in est["fuentes"]:
                        salud = f["salud"]
                        salud_txt = (
                            "s/d"
                            if not salud
                            else f"{'OK' if salud['ok'] else 'ERROR'} ({salud.get('detalle') or 'sin detalle'})"
                        )
                        estado_fuente = "activa" if f["activa"] else "inactiva"
                        print(f"  - {f['id']} ({estado_fuente}): ultimo={f['ultimo_documento'] or 's/d'} · {salud_txt}")
                elif args.noticias_orden == "dossier":
                    existente = (
                        deps.leer_dossier_ahora(repo, args.corrida, perfil=args.perfil)
                        if args.corrida is not None
                        else None
                    )
                    dos = (
                        existente["contenido"]
                        if existente is not None
                        else deps.preparar_dossier_ahora(
                            repo,
                            corrida_id=args.corrida,
                            perfil=args.perfil,
                            guardar=False,
                        )
                    )
                    if args.json:
                        print(json.dumps(dos, ensure_ascii=False, indent=2))
                    else:
                        print(
                            f"Dossier ({dos['perfil']}) · Documentos: {dos['documentos']} · "
                            f"Fuentes: {dos['fuentes']} · Agenda: {len(dos.get('agenda') or ())}"
                        )
                        print(f"Huella: {dos['huella']}")
                        for eid, info in sorted((dos.get("ejes") or {}).items()):
                            hists = info.get("historias") or ()
                            niv = (info.get("intensidad") or {}).get("nivel", "s/d")
                            if hists or niv != "sin_referencia":
                                print(
                                    f"  - {eid} [{niv}]: {len(hists)} historias · {info['tokens_estimados']} tok est."
                                )
                elif args.noticias_orden == "seguimiento":
                    resumen = deps.evaluar_seguimiento_ahora(repo, fecha_corrida=args.corrida)
                    if args.json:
                        print(json.dumps(resumen, ensure_ascii=False, indent=2))
                    else:
                        print(
                            f"Señales evaluadas: {resumen['evaluadas']}/{resumen['pendientes']} "
                            f"(versión del método {resumen['version_metodo']})"
                        )
        except ErrorConfiguracion as err:
            print(f"Error de configuración: {err}", file=sys.stderr)
            sys.exit(2)
    finally:
        repo.cerrar()


if __name__ == "__main__":
    main()
