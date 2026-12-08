"""Uso:  python -m inversor app | mensual [--ia] [--sin-bajar] | actualizar | backtest"""
import argparse
import sys

from . import backtest, db, ingesta, pipeline, servidor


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
    mensual.add_argument("--ia", action="store_true", help="suma el análisis con IA (usa la API, tiene costo)")
    mensual.add_argument("--sin-bajar", action="store_true", help="usa los datos ya guardados")
    sub.add_parser("actualizar", help="solo descarga datos")
    sub.add_parser("backtest", help="muestra la prueba histórica de las reglas")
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
    base = db.abrir()
    if args.orden == "actualizar":
        estado = ingesta.actualizar(base)
        db.guardar_foto(base, "fuentes", estado)
        base.commit()
        fallas = [e for e in estado if not e["ok"]]
        print(f"{len(estado) - len(fallas)} fuentes correctas, {len(fallas)} con problemas.")
        for e in fallas:
            print(f"  - {e['fuente']}: {e['detalle']}")
    elif args.orden == "mensual":
        datos = pipeline.mensual(base, ia=args.ia, actualizar=not args.sin_bajar)
        print(f"\nEstado: {datos['estado']}")
        for linea in datos["resumen"]:
            print(" -", linea)
        for f in datos["recomendacion"]["filas"]:
            print(f"   {f['ticker']:<10} {f['peso']:5.1f}%  {f['motivo']}")
        for aviso in datos["criticos"] + datos["avisos"]:
            print(" !", aviso)
        if datos.get("ia"):
            print(f"Costo estimado de la IA: US${datos['ia']['costo']:.2f}")
        print(f"Archivos en software/informes/{datos['archivos']}.html")
    elif args.orden == "backtest":
        resultado = backtest.correr(base)
        print(f"{resultado['meses']} meses desde {resultado['desde']} {resultado['nota']}")
        for e in resultado["estrategias"]:
            print(f"  {e['nombre']:<24} {e['cagr'] * 100:6.1f}% anual  peor caída {e['caida'] * 100:6.1f}%  "
                  f"{e['estado']}")


if __name__ == "__main__":
    main()
