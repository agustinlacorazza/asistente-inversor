"""Abre Inversor en su propia ventana, sin consola. Con --generar, además genera el informe del mes."""
import sys
from pathlib import Path


def avisar(mensaje):
    """Sin consola, un fallo tiene que verse en un cuadro de Windows."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, mensaje, "Inversor", 0x10)
    except (ImportError, AttributeError, OSError):
        print(mensaje, file=sys.stderr)


if sys.version_info < (3, 10):
    avisar("Se necesita Python 3.10 o más nuevo: https://www.python.org/downloads/")
    sys.exit(1)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codigo"))

try:
    from inversor.escritorio import principal as escritorio
except Exception as error:  # instalación incompleta o archivos dañados
    avisar(f"No se pudo abrir Inversor: {error}")
    sys.exit(1)

escritorio.main(sys.argv[1:])
