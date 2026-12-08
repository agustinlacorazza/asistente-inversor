"""Punto de entrada del software: sin argumentos abre el panel en el navegador."""
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Se necesita Python 3.10 o más nuevo: https://www.python.org/downloads/")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codigo"))

from inversor.__main__ import main  # noqa: E402

main(sys.argv[1:] or ["app"])
