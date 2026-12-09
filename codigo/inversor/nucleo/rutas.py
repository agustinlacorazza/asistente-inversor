"""Resolución única de carpetas para modo desarrollo, instalado y prueba (`10` §4)."""

from __future__ import annotations

import hashlib
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Mapping

ModoEjecucion = Literal["desarrollo", "instalado", "prueba"]

RAIZ: Path = Path(__file__).resolve().parents[3]
CONFIG: Path = RAIZ / "codigo" / "config"
SOFTWARE: Path = RAIZ / "software"
WEB: Path = SOFTWARE / "web"
_DATOS_INICIAL: Path = Path(os.environ.get("INVERSOR_DATOS") or SOFTWARE / "datos")
_INFORMES_INICIAL: Path = Path(os.environ.get("INVERSOR_INFORMES") or SOFTWARE / "informes")
DATOS: Path = _DATOS_INICIAL
INFORMES: Path = _INFORMES_INICIAL


def huella_ruta(carpeta: Path) -> str:
    """Devuelve 12 hex estables identificando la carpeta de datos."""
    canonica = str(carpeta.resolve()).lower().encode("utf-8")
    return hashlib.sha256(canonica).hexdigest()[:12]


@dataclass(frozen=True)
class Rutas:
    """Mapa cerrado de carpetas del programa según el modo de ejecución."""

    modo: ModoEjecucion
    programa: Path
    local: Path
    datos: Path
    descargas: Path
    informes: Path
    web: Path
    iconos: Path
    config: Path
    registro: Path
    huella_datos: str


def _carpeta_interna(programa: Path, nombre: str) -> Path:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        en_meipass = Path(meipass) / nombre
        if en_meipass.exists():
            return en_meipass
    return programa / nombre


def sincronizar_modulo(rutas_app: Rutas) -> None:
    """Actualiza las constantes del módulo para consumidores legados en modo congelado o aislado."""
    global CONFIG, WEB, DATOS, INFORMES
    CONFIG = rutas_app.config
    WEB = rutas_app.web
    DATOS = rutas_app.datos
    INFORMES = rutas_app.informes


def resolver_rutas(
    modo: ModoEjecucion = "desarrollo",
    *,
    env: Mapping[str, str] | None = None,
    pack_id: str = "Inversor",
    home: Path | None = None,
    programa_dir: Path | None = None,
) -> Rutas:
    """Resuelve todas las carpetas a partir del modo y variables de entorno."""
    entorno = os.environ if env is None else env
    usuario_home = home or Path.home()
    descargas = usuario_home / "Downloads" / "Inversor"

    if modo == "desarrollo":
        programa = programa_dir or RAIZ
        if env is None and DATOS != _DATOS_INICIAL:
            datos = Path(DATOS)
        elif entorno.get("INVERSOR_DATOS"):
            datos = Path(entorno["INVERSOR_DATOS"])
        else:
            datos = programa / "software" / "datos"

        if env is None and INFORMES != _INFORMES_INICIAL:
            informes = Path(INFORMES)
        elif entorno.get("INVERSOR_INFORMES"):
            informes = Path(entorno["INVERSOR_INFORMES"])
        elif entorno.get("INVERSOR_DATOS") or (env is None and DATOS != _DATOS_INICIAL):
            informes = datos / "informes"
        else:
            informes = programa / "software" / "informes"

        local = datos / "local"
        web = programa / "software" / "web"
        iconos = programa / "software" / "iconos"
        if not iconos.is_dir():
            iconos = web / "iconos"
        config_dir = programa / "codigo" / "config"
    else:
        programa = programa_dir or Path(sys.executable).resolve().parent
        nombre_app = "InversorPrueba" if modo == "prueba" else pack_id
        local_base = Path(entorno.get("LOCALAPPDATA") or usuario_home / "AppData" / "Local")
        appdata_base = Path(entorno.get("APPDATA") or usuario_home / "AppData" / "Roaming")
        local = local_base / nombre_app
        if entorno.get("INVERSOR_DATOS"):
            datos = Path(entorno["INVERSOR_DATOS"])
        else:
            datos = appdata_base / nombre_app
        informes = Path(entorno["INVERSOR_INFORMES"]) if entorno.get("INVERSOR_INFORMES") else (datos / "informes")
        web = _carpeta_interna(programa, "web")
        iconos = _carpeta_interna(programa, "iconos")
        config_dir = _carpeta_interna(programa, "config")

    return Rutas(
        modo=modo,
        programa=programa,
        local=local,
        datos=datos,
        descargas=descargas,
        informes=informes,
        web=web,
        iconos=iconos,
        config=config_dir,
        registro=datos / "registro",
        huella_datos=huella_ruta(datos),
    )
