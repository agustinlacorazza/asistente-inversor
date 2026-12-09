"""Exporta o verifica el esquema OpenAPI en `codigo/openapi.json` (`16` D-04 y §5)."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from inversor.api.app import crear_app

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "codigo" / "openapi.json"


def esquema_actual() -> dict:
    with tempfile.TemporaryDirectory(prefix="inversor-openapi-", ignore_cleanup_errors=True) as tmp:
        from inversor.adaptadores.base import RepositorioSQLite

        app = crear_app(puerto=8765, abrir_repo=lambda: RepositorioSQLite.abrir(Path(tmp) / "openapi.db"))
        try:
            return app.openapi()
        finally:
            app.state.inversor.gestor.cerrar(esperar=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Exporta o verifica codigo/openapi.json")
    parser.add_argument("--verificar", action="store_true", help="Falla si codigo/openapi.json difiere del código")
    args = parser.parse_args(argv)

    generado = esquema_actual()
    texto = json.dumps(generado, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

    if args.verificar:
        if not DESTINO.is_file():
            print(f"Falta {DESTINO}", file=sys.stderr)
            return 1
        actual = DESTINO.read_text(encoding="utf-8")
        if actual != texto:
            print(
                "codigo/openapi.json no coincide con la API actual. Corré scripts/exportar_openapi.py.", file=sys.stderr
            )
            return 1
        print("OpenAPI verificado correctamente.")
        return 0

    DESTINO.write_text(texto, encoding="utf-8")
    print(f"OpenAPI exportado en {DESTINO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
