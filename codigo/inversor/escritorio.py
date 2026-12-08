"""Aplicación de escritorio: ventana propia, instancia única y accesos directos (Windows)."""
import os
from pathlib import Path

NAVEGADORES = (("msedge.exe", ("Microsoft", "Edge", "Application")),
               ("chrome.exe", ("Google", "Chrome", "Application")))


def _del_registro(nombre):
    """Ruta registrada en Windows para un programa (clave App Paths), o None."""
    try:
        import winreg
    except ImportError:
        return None
    clave = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{nombre}"
    for raiz in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            return winreg.QueryValue(raiz, clave).strip('"')
        except OSError:
            pass
    return None


def buscar_navegador(entorno=os.environ, existe=os.path.isfile, registro=_del_registro):
    """Edge primero, Chrome después. Devuelve la ruta del ejecutable o None."""
    carpetas = [entorno[v] for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA") if entorno.get(v)]
    for nombre, subcarpetas in NAVEGADORES:
        for carpeta in carpetas:
            ruta = str(Path(carpeta, *subcarpetas, nombre))
            if existe(ruta):
                return ruta
        ruta = registro(nombre)
        if ruta and existe(ruta):
            return ruta
    return None
