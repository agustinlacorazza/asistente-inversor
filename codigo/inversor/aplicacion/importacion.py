"""Importación de datos de versión previa sin alterar el origen y borrado total (`10` §11.2-§11.3)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Callable

from inversor.nucleo.errores import Conflicto, ErrorConfiguracion

_ARCHIVOS_CONFIG = ("perfil_usuario.json", "planes_usuario.json", "universo.json", "bonos.json")

InspeccionFn = Callable[[Path], tuple[int, str | None]]
CopiaBdFn = Callable[[Path, Path], None]


def detectar_origen_importacion(
    origen_candidato: Path | None,
    destino_actual: Path,
    *,
    inspeccionar_bd: InspeccionFn,
    accesos_viejos: list[str] | None = None,
) -> dict[str, Any]:
    """Inspecciona en solo lectura una carpeta candidata para importar (`10` §11.2)."""
    cant_actual, _ = inspeccionar_bd(destino_actual / "inversor.db")
    ya_hay_datos = cant_actual > 0
    if origen_candidato is None or not origen_candidato.is_dir():
        return {
            "encontrado": False,
            "origen": None,
            "corridas": 0,
            "ultima_fecha": None,
            "tiene_claves": False,
            "ya_hay_datos": ya_hay_datos,
            "accesos_viejos": list(accesos_viejos or []),
        }
    try:
        mismo = origen_candidato.resolve() == destino_actual.resolve()
    except OSError:
        mismo = False
    origen_bd = origen_candidato / "inversor.db"
    if mismo or not origen_bd.is_file():
        return {
            "encontrado": False,
            "origen": None,
            "corridas": 0,
            "ultima_fecha": None,
            "tiene_claves": False,
            "ya_hay_datos": ya_hay_datos,
            "accesos_viejos": list(accesos_viejos or []),
        }
    corridas, ultima_fecha = inspeccionar_bd(origen_bd)
    tiene_claves = (origen_candidato / "secretos" / "ia.bin").is_file()
    return {
        "encontrado": True,
        "origen": str(origen_candidato),
        "corridas": corridas,
        "ultima_fecha": ultima_fecha,
        "tiene_claves": tiene_claves,
        "ya_hay_datos": ya_hay_datos,
        "accesos_viejos": list(accesos_viejos or []),
    }


def importar_datos_existentes(
    origen: Path,
    destino_datos: Path,
    destino_informes: Path,
    *,
    inspeccionar_bd: InspeccionFn,
    copiar_bd: CopiaBdFn,
    origen_informes: Path | None = None,
    confirmado_reemplazo: bool = False,
    repo_factory: Callable[[], Any] | None = None,
) -> dict[str, Any]:
    """Copia (nunca mueve ni edita el original) base, configs, bóveda e informes al destino."""
    origen = Path(origen)
    if not origen.is_absolute() or not origen.is_dir():
        raise ErrorConfiguracion("La carpeta de origen a importar debe existir y ser una ruta absoluta.")
    origen_bd = origen / "inversor.db"
    if not origen_bd.is_file():
        raise ErrorConfiguracion("La carpeta elegida no contiene una base inversor.db.")
    if origen.resolve() == Path(destino_datos).resolve():
        raise Conflicto("La carpeta de origen coincide con la carpeta actual de datos.")

    cant_actual, _ = inspeccionar_bd(Path(destino_datos) / "inversor.db")
    if cant_actual > 0:
        if not confirmado_reemplazo:
            raise Conflicto("Ya hay datos en esta instalación; confirmá que querés reemplazarlos.")
        if repo_factory is not None:
            repo = repo_factory()
            try:
                repo.respaldo(conservar=12)
            finally:
                repo.cerrar()

    copiar_bd(origen_bd, Path(destino_datos) / "inversor.db")

    for nombre in _ARCHIVOS_CONFIG:
        src_cfg = origen / nombre
        if src_cfg.is_file():
            shutil.copy2(src_cfg, Path(destino_datos) / nombre)

    src_boveda = origen / "secretos" / "ia.bin"
    boveda_copiada = False
    if src_boveda.is_file():
        dst_boveda = Path(destino_datos) / "secretos" / "ia.bin"
        dst_boveda.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_boveda, dst_boveda)
        boveda_copiada = True

    informes_copiados = 0
    carpeta_inf_src = origen_informes or (origen.parent / "informes")
    if carpeta_inf_src.is_dir() and carpeta_inf_src.resolve() != Path(destino_informes).resolve():
        Path(destino_informes).mkdir(parents=True, exist_ok=True)
        for archivo in carpeta_inf_src.iterdir():
            if archivo.is_file():
                shutil.copy2(archivo, Path(destino_informes) / archivo.name)
                informes_copiados += 1

    corridas = 0
    if repo_factory is not None:
        repo = repo_factory()
        try:
            corridas = len(repo.listar_corridas(limite=5000))
            repo.registrar_auditoria(
                "datos.importados",
                str(origen),
                {"corridas": corridas, "boveda": boveda_copiada, "informes": informes_copiados},
            )
        finally:
            repo.cerrar()

    return {
        "corridas": corridas,
        "boveda_copiada": boveda_copiada,
        "informes_copiados": informes_copiados,
    }


def borrar_datos_y_claves(
    confirmacion: str,
    *,
    destino_datos: Path,
    destino_informes: Path,
    carpeta_descargas: Path,
    guardar_respaldo_descargas: bool = True,
    repo_factory: Callable[[], Any] | None = None,
    borrar_claves_cb: Callable[[], None] | None = None,
) -> dict[str, Any]:
    """Borra datos y claves tras confirmar con `BORRAR`, ofreciendo respaldo previo (`10` §11.3)."""
    if confirmacion != "BORRAR":
        raise ErrorConfiguracion("Para confirmar el borrado completo debés escribir BORRAR.")

    respaldo_ruta: str | None = None
    if guardar_respaldo_descargas and repo_factory is not None and (Path(destino_datos) / "inversor.db").is_file():
        repo = repo_factory()
        try:
            carpeta_descargas.mkdir(parents=True, exist_ok=True)
            copia = repo.copia_en(carpeta_descargas, "inversor-respaldo-final")
            respaldo_ruta = str(copia)
        finally:
            repo.cerrar()

    if borrar_claves_cb is not None:
        borrar_claves_cb()

    for carpeta in (Path(destino_informes), Path(destino_datos)):
        if carpeta.is_dir():
            shutil.rmtree(carpeta, ignore_errors=True)

    return {"borrado": True, "respaldo": respaldo_ruta}
