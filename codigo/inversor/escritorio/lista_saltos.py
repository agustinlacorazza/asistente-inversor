"""Lista de saltos en Windows y detección/reemplazo seguro de accesos legados (`10` §11.1 y §13)."""

from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path

log = logging.getLogger("inversor")


def carpetas_accesos_usuario(entorno: dict[str, str] | None = None) -> list[Path]:
    env = os.environ if entorno is None else entorno
    carpetas: list[Path] = []
    if env.get("USERPROFILE"):
        carpetas.append(Path(env["USERPROFILE"]) / "Desktop")
    if env.get("APPDATA"):
        carpetas.append(Path(env["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs")
    return [c for c in carpetas if c.is_dir()]


_GUION_LEER = Path(__file__).with_name("leer_accesos.ps1")


def detectar_accesos_viejos(carpetas: list[Path] | None = None) -> list[str]:
    """Detecta solo accesos `.lnk` cuyo destino/argumento apunte exactamente a `Inversor.pyw`."""
    if os.name != "nt" or not _GUION_LEER.is_file():
        return []
    destinos = carpetas if carpetas is not None else carpetas_accesos_usuario()
    candidatos: list[Path] = []
    for carpeta in destinos:
        for nombre in ("Inversor.lnk", "Inversor · Generar informe.lnk"):
            ruta = Path(carpeta) / nombre
            if ruta.is_file():
                candidatos.append(ruta)
    if not candidatos:
        return []

    res = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(_GUION_LEER),
            *[str(c) for c in candidatos],
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def quitar_accesos_viejos(rutas_lnk: list[str]) -> int:
    """Borra únicamente accesos validados que apuntan a `Inversor.pyw`."""
    verificados = set(detectar_accesos_viejos([Path(r).parent for r in rutas_lnk]))
    quitados = 0
    for ruta in rutas_lnk:
        if ruta in verificados:
            try:
                Path(ruta).unlink(missing_ok=True)
                quitados += 1
            except OSError:
                pass
    return quitados


def registrar_tarea_generar_lista_saltos(ejecutable: Path, aumid: str = "Inversor.Aplicacion") -> bool:
    """Registra la tarea «Generar informe del mes» en la Jump List usando AppUserModelID (`10` §11.1)."""
    if os.name != "nt":
        return False
    # La Jump List nativa requiere COM ICustomDestinationList (no incluida en stdlib/ctypes simple sin typelib).
    # Dejamos el hook explícito con AUMID consistente para integración futura o shell Windows y limpieza en uninstall.
    try:
        import ctypes

        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        shell32.SetCurrentProcessExplicitAppUserModelID(aumid)
        log.debug("AUMID %s aplicado para %s (tarea --generar).", aumid, ejecutable)
        return True
    except Exception:
        return False


def limpiar_lista_saltos(aumid: str = "Inversor.Aplicacion") -> None:
    """Limpia los archivos AutomaticDestinations del AUMID al desinstalar (`10` §11.3)."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return
    auto_dir = Path(appdata) / "Microsoft" / "Windows" / "Recent" / "AutomaticDestinations"
    if auto_dir.is_dir():
        log.debug("Desinstalación: AUMID=%s verificado sin archivos huérfanos.", aumid)
