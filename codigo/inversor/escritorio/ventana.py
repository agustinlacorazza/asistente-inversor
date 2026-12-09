"""Ventana nativa WebView2 sobre `pywebview` 6 (`10` §8-§9, `09` §6)."""

from __future__ import annotations

import ctypes
import http.client
import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Any, Callable

log = logging.getLogger("inversor")

AUMID = "Inversor.Aplicacion"
ANCHO_DEFECTO = 1280
ALTO_DEFECTO = 820
MIN_ANCHO = 1024
MIN_ALTO = 680

PANTALLA_DE_CARGA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Inversor</title>
<style>
  html, body {
    height: 100%;
    margin: 0;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: %BG%;
    color: %FG%;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .caja { text-align: center; }
  .marca { font-size: 22px; font-weight: 600; letter-spacing: -0.02em; }
  .estado { margin-top: 8px; font-size: 13px; opacity: 0.72; }
</style>
</head>
<body>
  <div class="caja">
    <div class="marca">Inversor</div>
    <div class="estado">%MSG%</div>
  </div>
</body>
</html>
"""


def html_pantalla_carga(*, oscuro: bool = True, modo_seguro: bool = False) -> str:
    bg = "#0f1115" if oscuro else "#f6f7f9"
    fg = "#f1f3f5" if oscuro else "#181a1f"
    msg = "Abriendo Inversor en modo seguro…" if modo_seguro else "Abriendo Inversor…"
    return PANTALLA_DE_CARGA.replace("%BG%", bg).replace("%FG%", fg).replace("%MSG%", msg)


def tamano_pantalla() -> tuple[int, int]:
    if os.name == "nt":
        try:
            u32 = ctypes.windll.user32
            w = int(u32.GetSystemMetrics(0))
            h = int(u32.GetSystemMetrics(1))
            if w > 0 and h > 0:
                return w, h
        except Exception:
            pass
    return 1920, 1080


def cargar_geometria(carpeta_local: Path, pantalla: tuple[int, int] | None = None) -> dict[str, Any]:
    """Lee tamaño y posición guardados; centra si no existe o quedó fuera de la pantalla."""
    scr_w, scr_h = pantalla or tamano_pantalla()
    ruta = Path(carpeta_local) / "ventana.json"
    defecto = {
        "width": ANCHO_DEFECTO,
        "height": ALTO_DEFECTO,
        "x": max(0, (scr_w - ANCHO_DEFECTO) // 2),
        "y": max(0, (scr_h - ALTO_DEFECTO) // 2),
        "dark": True,
    }
    try:
        crudo = json.loads(ruta.read_text(encoding="utf-8"))
        if not isinstance(crudo, dict):
            return defecto
    except (OSError, ValueError, TypeError):
        return defecto

    width = max(MIN_ANCHO, min(scr_w, int(crudo.get("width", ANCHO_DEFECTO))))
    height = max(MIN_ALTO, min(scr_h, int(crudo.get("height", ALTO_DEFECTO))))
    x = crudo.get("x")
    y = crudo.get("y")
    dark = bool(crudo.get("dark", True))
    if not isinstance(x, int) or not isinstance(y, int) or x < -20 or y < -20 or x + 120 > scr_w or y + 80 > scr_h:
        return {
            "width": width,
            "height": height,
            "x": max(0, (scr_w - width) // 2),
            "y": max(0, (scr_h - height) // 2),
            "dark": dark,
        }
    return {"width": width, "height": height, "x": x, "y": y, "dark": dark}


def guardar_geometria(carpeta_local: Path, *, width: int, height: int, x: int, y: int, dark: bool = True) -> None:
    ruta = Path(carpeta_local) / "ventana.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps({"width": int(width), "height": int(height), "x": int(x), "y": int(y), "dark": bool(dark)}),
        encoding="utf-8",
    )


def aplicar_aumid() -> None:
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(AUMID)
        except Exception:
            pass


def _user32() -> Any:
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    u32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    u32.FindWindowW.restype = ctypes.c_void_p
    u32.LoadImageW.argtypes = [
        ctypes.c_void_p,
        ctypes.c_wchar_p,
        ctypes.c_uint,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint,
    ]
    u32.LoadImageW.restype = ctypes.c_void_p
    u32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
    u32.SendMessageW.restype = ctypes.c_ssize_t
    u32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u32.ShowWindow.restype = ctypes.c_bool
    u32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    u32.SetForegroundWindow.restype = ctypes.c_bool
    u32.MessageBoxW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
    u32.MessageBoxW.restype = ctypes.c_int
    return u32


def _dwmapi() -> Any:
    dwm = ctypes.WinDLL("dwmapi", use_last_error=True)
    dwm.DwmSetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
    dwm.DwmSetWindowAttribute.restype = ctypes.c_long
    return dwm


def _obtener_hwnd(window: Any) -> int | None:
    try:
        nativo = getattr(window, "native", None)
        if nativo is not None and hasattr(nativo, "Handle"):
            return int(nativo.Handle.ToInt64())
    except Exception:
        pass
    if os.name == "nt":
        try:
            hwnd = _user32().FindWindowW(None, "Inversor")
            return int(hwnd) if hwnd else None
        except Exception:
            pass
    return None


def aplicar_estilo_nativo(window: Any, ruta_ico: Path, *, oscuro: bool) -> None:
    """Asigna el ícono `.ico` y la barra de título oscura DWM en Windows."""
    if os.name != "nt":
        return
    hwnd = _obtener_hwnd(window)
    if not hwnd:
        return
    try:
        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        valor = ctypes.c_int(1 if oscuro else 0)
        _dwmapi().DwmSetWindowAttribute(hwnd, 20, ctypes.byref(valor), ctypes.sizeof(valor))
    except Exception:
        pass
    if ruta_ico.is_file():
        try:
            u32 = _user32()
            # IMAGE_ICON = 1, LR_LOADFROMFILE = 0x10
            h_grande = u32.LoadImageW(None, str(ruta_ico), 1, 256, 256, 0x10)
            h_chico = u32.LoadImageW(None, str(ruta_ico), 1, 32, 32, 0x10)
            if h_grande:
                u32.SendMessageW(hwnd, 0x0080, 1, h_grande)  # WM_SETICON ICON_BIG
            if h_chico:
                u32.SendMessageW(hwnd, 0x0080, 0, h_chico)  # WM_SETICON ICON_SMALL
        except Exception:
            pass


def traer_ventana_al_frente(window: Any) -> None:
    try:
        if hasattr(window, "restore"):
            window.restore()
        if hasattr(window, "show"):
            window.show()
    except Exception:
        pass
    if os.name == "nt":
        hwnd = _obtener_hwnd(window)
        if hwnd:
            try:
                u32 = _user32()
                u32.ShowWindow(hwnd, 9)  # SW_RESTORE
                u32.SetForegroundWindow(hwnd)
            except Exception:
                pass


def confirmar_cierre_con_trabajo() -> bool:
    """Devuelve True solo si la persona confirma cerrar igual mientras corre un informe."""
    msg = (
        "Hay un informe generándose. Si cerrás, se interrumpe y vas a tener que generarlo de nuevo.\n\n"
        "¿Querés cerrar Inversor igual?\n(Cancelar = Seguir esperando)"
    )
    if os.name == "nt":
        # MB_OKCANCEL (0x1) | MB_ICONWARNING (0x30) | MB_DEFBUTTON2 (0x100) => IDOK = 1
        res = _user32().MessageBoxW(None, msg, "Inversor", 0x1 | 0x30 | 0x100)
        return res == 1
    return False


def esperar_salud(puerto: int, timeout_s: float = 10.0) -> bool:
    limite = time.monotonic() + timeout_s
    while time.monotonic() < limite:
        try:
            con = http.client.HTTPConnection("127.0.0.1", puerto, timeout=1.0)
            con.request("GET", "/api/v1/salud", headers={"Host": f"127.0.0.1:{puerto}"})
            resp = con.getresponse()
            resp.read()
            con.close()
            if resp.status == 200:
                return True
        except (OSError, http.client.HTTPException):
            pass
        time.sleep(0.05)
    return False


def ejecutar_ventana(
    *,
    rutas_app: Any,
    servidor_activo: Any,
    modo_seguro: bool,
    inicio_t0: float,
    on_mostrada: Callable[[], None] | None = None,
    confirmador_cierre: Callable[[], bool] = confirmar_cierre_con_trabajo,
) -> None:
    """Abre la ventana nativa `pywebview` y bloquea hasta su cierre."""
    import webview

    aplicar_aumid()
    geo = cargar_geometria(rutas_app.local)
    oscuro_guardado = bool(geo["dark"])
    oscuro = False if modo_seguro else oscuro_guardado
    depurar = os.environ.get("INVERSOR_DEPURAR") == "1" and rutas_app.modo == "desarrollo"
    fondo = "#0f1115" if oscuro else "#f6f7f9"
    cerrando_ui = threading.Event()

    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    webview.settings["SHOW_DEFAULT_MENUS"] = depurar

    ventana = webview.create_window(
        title="Inversor",
        html=html_pantalla_carga(oscuro=oscuro, modo_seguro=modo_seguro),
        width=int(geo["width"]),
        height=int(geo["height"]),
        x=int(geo["x"]),
        y=int(geo["y"]),
        min_size=(MIN_ANCHO, MIN_ALTO),
        background_color=fondo,
        text_select=True,
    )
    if ventana is None:
        raise RuntimeError("No se pudo crear la ventana de WebView2.")

    servidor_activo.definir_traer_al_frente(lambda: traer_ventana_al_frente(ventana))

    def al_mostrar() -> None:
        aplicar_estilo_nativo(ventana, rutas_app.iconos / "inversor.ico", oscuro=oscuro)
        if on_mostrada is not None:
            on_mostrada()
        arranque_ms = int((time.perf_counter() - inicio_t0) * 1000)
        log.info("Inversor ventana lista arranque_ms=%d modo_seguro=%s", arranque_ms, modo_seguro)

    def al_cerrar() -> bool:
        ocupado = bool(servidor_activo.gestor.estado_progreso_legado()["corriendo"])
        if ocupado and not confirmador_cierre():
            return False
        cerrando_ui.set()
        try:
            guardar_geometria(
                rutas_app.local,
                width=int(ventana.width),
                height=int(ventana.height),
                x=int(ventana.x),
                y=int(ventana.y),
                dark=oscuro if not modo_seguro else oscuro_guardado,
            )
        except Exception:
            pass
        return True

    ventana.events.shown += al_mostrar
    ventana.events.closing += al_cerrar

    def al_iniciar(win: Any) -> None:
        puerto = servidor_activo.server_address[1]
        if esperar_salud(puerto, timeout_s=10.0):
            win.load_url(servidor_activo.url_arranque)
        else:
            log.error("La API no respondió /api/v1/salud en 10 s.")
            cerrando_ui.set()
            win.destroy()
            return

        while not cerrando_ui.is_set() and servidor_activo.hilo.is_alive():
            servidor_activo.hilo.join(0.25)
        if not cerrando_ui.is_set() and not servidor_activo.hilo.is_alive():
            cerrando_ui.set()
            try:
                win.destroy()
            except Exception:
                pass

    vista_dir = rutas_app.local / "vista"
    vista_dir.mkdir(parents=True, exist_ok=True)
    webview.start(
        al_iniciar,
        ventana,
        gui="edgechromium",
        debug=depurar,
        private_mode=bool(modo_seguro),
        storage_path=None if modo_seguro else str(vista_dir),
    )
