"""Lanzador de desarrollo sin consola (`10` §13): sincroniza `.venv` solo si cambió `uv.lock`."""

import ctypes
import hashlib
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
LOCK = RAIZ / "uv.lock"
VENV = RAIZ / ".venv"
PYTHON = VENV / "Scripts" / "python.exe"
PYTHONW = VENV / "Scripts" / "pythonw.exe"
MARCA_HASH = VENV / ".uv_lock_hash"
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def avisar(mensaje: str) -> None:
    if os.name == "nt":
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        u32.MessageBoxW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
        u32.MessageBoxW.restype = ctypes.c_int
        u32.MessageBoxW(None, mensaje, "Inversor", 0x10)
    else:
        print(mensaje, file=sys.stderr)


def asegurar_entorno() -> None:
    if not LOCK.is_file():
        return
    huella = hashlib.sha256(LOCK.read_bytes()).hexdigest()
    actual = MARCA_HASH.read_text(encoding="utf-8").strip() if MARCA_HASH.is_file() else ""
    if PYTHONW.is_file() and actual == huella:
        return
    res = subprocess.run(
        ["uv", "sync", "--frozen"],
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=SIN_VENTANA,
    )
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or res.stdout.strip() or f"uv sync falló ({res.returncode})")
    MARCA_HASH.parent.mkdir(parents=True, exist_ok=True)
    MARCA_HASH.write_text(huella, encoding="utf-8")


def _en_venv_actual() -> bool:
    actual = Path(sys.executable).resolve()
    return actual in {PYTHON.resolve(), PYTHONW.resolve()}


def main() -> int:
    try:
        asegurar_entorno()
        if _en_venv_actual():
            codigo_dir = str(RAIZ / "codigo")
            if codigo_dir not in sys.path:
                sys.path.insert(0, codigo_dir)
            from inversor.escritorio import principal

            principal.main(sys.argv[1:])
            return 0

        if not PYTHONW.is_file():
            raise FileNotFoundError(f"No existe {PYTHONW}")
        entorno = os.environ.copy()
        entorno.setdefault("PYTHONPATH", str(RAIZ / "codigo"))
        args = sys.argv[1:]
        if any(a in {"-h", "--help", "--instalar", "--quitar"} for a in args):
            res = subprocess.run(
                [str(PYTHON if PYTHON.is_file() else PYTHONW), "-m", "inversor.escritorio.principal", *args],
                cwd=str(RAIZ),
                env=entorno,
            )
            return int(res.returncode)
        subprocess.Popen(
            [str(PYTHONW), "-m", "inversor.escritorio.principal", *args],
            cwd=str(RAIZ),
            env=entorno,
            creationflags=SIN_VENTANA,
        )
        return 0
    except Exception as exc:
        avisar(f"No se pudo abrir Inversor: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
