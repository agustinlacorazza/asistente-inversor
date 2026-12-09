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
    parser = argparse.ArgumentParser(prog="inversor", description="Análisis mensual de inversiones.")
    sub = parser.add_subparsers(dest="orden", required=True)
    app = sub.add_parser("app", help="abre el panel en el navegador")
    app.add_argument("--puerto", type=int, default=8765)
    app.add_argument("--sin-navegador", action="store_true")
    mensual = sub.add_parser("mensual", help="genera el informe del mes")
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
    sub.add_parser("costos", help="muestra la tabla de comisiones por broker y clase")
    plan = sub.add_parser("plan", help="plan a 3 o 6 meses, o su prueba histórica (plan validar)")
    plan.add_argument("accion", nargs="?", choices=["validar"])
    plan.add_argument("--riesgo", choices=["moderado", "alto"], default="moderado")
    plan.add_argument("--meses", type=int, choices=[3, 6], default=6)
    plan.add_argument("--monto", type=float, help="en pesos; si falta, el aporte del mes")
    plan.add_argument("--sin-bajar", action="store_true", help="usa los datos ya guardados")
    plan.add_argument("--json", action="store_true")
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
        except ErrorConfiguracion as err:
            print(f"Error de configuración: {err}", file=sys.stderr)
            sys.exit(2)
    finally:
        repo.cerrar()


if __name__ == "__main__":
    main()
