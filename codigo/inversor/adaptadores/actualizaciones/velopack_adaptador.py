"""Adaptador de Velopack para buscar, descargar y aplicar actualizaciones (`10` §7)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from inversor.nucleo.errores import ErrorActualizacion


def cargar_config_actualizaciones(ruta_programa: Path | None = None) -> dict[str, str]:
    """Lee `actualizaciones.json` embebido o desde `empaquetado/actualizaciones.json`."""
    candidatos: list[Path] = []
    if ruta_programa is not None:
        candidatos.append(Path(ruta_programa) / "actualizaciones.json")
        candidatos.append(Path(ruta_programa) / "empaquetado" / "actualizaciones.json")
    raiz_repo = Path(__file__).resolve().parents[4]
    candidatos.append(raiz_repo / "empaquetado" / "actualizaciones.json")
    for ruta in candidatos:
        if ruta.is_file():
            try:
                datos = json.loads(ruta.read_text(encoding="utf-8"))
                if isinstance(datos, dict):
                    return {str(k): str(v) for k, v in datos.items()}
            except (OSError, ValueError, TypeError):
                pass
    return {
        "origen": str(raiz_repo / "publicaciones"),
        "canal": "estable",
        "origen_desarrollo": str(raiz_repo / "software" / "datos"),
        "informes_desarrollo": str(raiz_repo / "software" / "informes"),
    }


def limpiar_claves_windows(servicio: str = "inversor") -> None:
    """Elimina las credenciales guardadas de Inversor en el Administrador de Windows (`10` §11.3)."""
    try:
        import keyring
    except ImportError:
        return
    for proveedor in ("gemini", "claude", "openai", "openrouter", "local", "ppi", "pin"):
        try:
            if keyring.get_password(servicio, proveedor) is not None:
                keyring.delete_password(servicio, proveedor)
        except Exception:
            pass


class AdaptadorVelopack:
    """Implementación de `PuertoActualizaciones` usando `velopack.UpdateManager`."""

    def __init__(self, *, pack_id: str | None = None, allow_downgrade: bool = False) -> None:
        self._pack_id = pack_id
        self._allow_downgrade = allow_downgrade

    def _manager(self, origen: str, canal: str | None) -> Any:
        import velopack

        opciones = velopack.UpdateOptions(
            AllowVersionDowngrade=self._allow_downgrade,
            MaximumDeltasBeforeFallback=10,
            ExplicitChannel=canal,
        )
        return velopack.UpdateManager(origen, options=opciones)

    def buscar(self, origen: str, *, canal: str | None = None) -> dict[str, Any] | None:
        try:
            mgr = self._manager(origen, canal)
            info = mgr.check_for_updates()
        except Exception as exc:
            raise ErrorActualizacion(str(exc)) from exc
        if info is None:
            return None
        asset = info.TargetFullRelease
        return {
            "version": str(asset.Version),
            "notas": str(getattr(asset, "NotesMarkdown", "") or ""),
            "archivo": str(getattr(asset, "FileName", "") or ""),
            "tamano": int(getattr(asset, "Size", 0) or 0),
            "info": (origen, canal, info),
        }

    def descargar(self, origen: str, info_cruda: Any, *, canal: str | None = None) -> None:
        origen_guardado, canal_guardado, info = info_cruda
        try:
            mgr = self._manager(origen_guardado or origen, canal or canal_guardado)
            mgr.download_updates(info)
        except Exception as exc:
            raise ErrorActualizacion(str(exc)) from exc

    def aplicar_y_reiniciar(self, info_cruda: Any, args: tuple[str, ...] = ()) -> None:
        origen_guardado, canal_guardado, info = info_cruda
        mgr = self._manager(origen_guardado, canal_guardado)
        if args:
            mgr.apply_updates_and_restart_with_args(info, list(args))
        else:
            mgr.apply_updates_and_restart(info)

    def aplicar_al_cerrar(self, info_cruda: Any) -> None:
        origen_guardado, canal_guardado, info = info_cruda
        mgr = self._manager(origen_guardado, canal_guardado)
        mgr.apply_updates_and_exit(info)

    def aplicar_silencioso_sin_reiniciar(self, info_cruda: Any) -> None:
        """Aplica la actualización en silencio y espera sin relanzar UI (pruebas automáticas)."""
        origen_guardado, canal_guardado, info = info_cruda
        mgr = self._manager(origen_guardado, canal_guardado)
        mgr.wait_exit_then_apply_updates(info, silent=True, restart=False)


def carpeta_actualizacion_origen_existe(origen: str) -> bool:
    if origen.startswith("https://"):
        return True
    return Path(origen).is_dir() or bool(shutil.which("git"))
