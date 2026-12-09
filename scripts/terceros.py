"""Genera `TERCEROS.txt` con versiones y licencias declaradas de paquetes instalados (`10` §5 y §7.6)."""

from __future__ import annotations

import argparse
from importlib import metadata
from pathlib import Path


def generar_terceros(salida: Path) -> Path:
    lineas = [
        "INFORME DE LICENCIAS DE TERCEROS — Inversor",
        "=" * 60,
        "",
    ]
    vistos: set[str] = set()
    dists = sorted(metadata.distributions(), key=lambda d: (d.metadata.get("Name") or "").lower())
    for dist in dists:
        nombre = (dist.metadata.get("Name") or "").strip()
        if not nombre or nombre.lower() == "inversor":
            continue
        clave = nombre.lower()
        if clave in vistos:
            continue
        vistos.add(clave)
        version = dist.version or "s/d"
        licencia = (dist.metadata.get("License-Expression") or dist.metadata.get("License") or "ver metadatos").strip()
        licencia_una_linea = " ".join(licencia.splitlines())[:160]
        url = (dist.metadata.get("Home-page") or "").strip()
        linea = f"- {nombre} ({version}) · Licencia: {licencia_una_linea}"
        if url:
            linea += f" · {url}"
        lineas.append(linea)

    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return salida


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera TERCEROS.txt")
    parser.add_argument("--salida", type=Path, default=Path("build/TERCEROS.txt"))
    args = parser.parse_args()
    ruta = generar_terceros(args.salida)
    print(f"TERCEROS generado en {ruta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
