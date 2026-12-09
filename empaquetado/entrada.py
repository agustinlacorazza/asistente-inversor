"""Punto de entrada del ejecutable empaquetado (`10` §5): atiende Velopack primero, luego la app."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _nombre_app() -> str:
    exe = Path(sys.executable).name.lower()
    if os.environ.get("INVERSOR_PACK_ID") == "InversorPrueba" or "inversorprueba" in exe:
        return "InversorPrueba"
    return "Inversor"


def _carpeta_local() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    return base / _nombre_app()


def _marcar_primer_uso(_version: str) -> None:
    try:
        marca = _carpeta_local() / "primer_uso.marca"
        marca.parent.mkdir(parents=True, exist_ok=True)
        marca.write_text(_version or "1", encoding="utf-8")
    except OSError:
        pass


def _marcar_recien_actualizado(_version: str) -> None:
    try:
        marca = _carpeta_local() / "recien_actualizada.marca"
        marca.parent.mkdir(parents=True, exist_ok=True)
        marca.write_text(_version or "1", encoding="utf-8")
    except OSError:
        pass


def _limpiar_antes_de_desinstalar(_version: str) -> None:
    try:
        from inversor.escritorio.lista_saltos import limpiar_lista_saltos

        limpiar_lista_saltos()
    except Exception:
        pass


def main() -> int:
    import velopack

    app = velopack.App()
    app.on_first_run(_marcar_primer_uso)
    app.on_restarted(_marcar_recien_actualizado)
    app.on_before_uninstall_fast_callback(_limpiar_antes_de_desinstalar)
    app.run()

    from inversor.escritorio.principal import main as iniciar_escritorio

    iniciar_escritorio(sys.argv[1:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
