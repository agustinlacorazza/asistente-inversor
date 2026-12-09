# Plan E7a · Ventana nativa e instancia única

Ejecución autónoma de la etapa E7a según `instrucciones/13_estado_del_arte/12_etapas_y_prompts.md` § E7a, `10_escritorio.md` §2–§4 y §8–§15, `09_seguridad.md` §6, `11_calidad_y_pruebas.md` §10.1 y `16_auditoria_y_contratos.md` §2.8.

## Referencias oficiales de `pywebview` 6.2.1 (Windows / WebView2)
- `webview.create_window(title, url=None, html=None, width=..., height=..., x=..., y=..., min_size=(1024, 680), background_color=..., text_select=True)` — sin `js_api`.
- `webview.start(func=..., gui="edgechromium", debug=..., private_mode=False, storage_path=...)`.
- `webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True`, `webview.settings["SHOW_DEFAULT_MENUS"] = debug`.
- Eventos de ventana: `ventana.events.closing` (retornar `False` cancela el cierre) y `ventana.events.shown` (seteo de ícono nativo `.ico` y barra oscura vía `ctypes` `DwmSetWindowAttribute` `DWMWA_USE_IMMERSIVE_DARK_MODE=20`, AUMID `Inversor.Aplicacion`).

## Pasos
1. **Rama, `pywebview` e íconos (B0):** mover `pywebview>=5.3` a `[project.dependencies]`, copiar `software/web/iconos/*` a `software/iconos/`.
2. **`nucleo/rutas.py` (`Rutas`) y `escritorio/modo.py` (B1):** resolver carpetas `programa`, `local`, `datos`, `descargas`, `informes`, `web`, `iconos`, `config`, `registro`, `huella_datos` en modo `desarrollo`/`instalado`/`prueba` cumpliendo `mypy --strict`; actualizar `SaludAPI` y `DiagnosticoAPI`.
3. **Rutas `/api/v1/app/*` y retiro de `vigia.py` (B2):** `/api/v1/app/abrir-descargas` y `abrir-datos`, callback de traer al frente en `/api/v1/app/mostrar`, retiro de `vigia.py`, `/api/latido`, `/api/adios`, `/api/abrir` y del latido periódico en `software/web/app.js`, re-exportar `openapi.json`.
4. **Mutex, `instancia.json`, modo seguro y ventana `pywebview` (B3):** `escritorio/instancia.py` (`CreateMutexW` + `Instancia` `16` §2.8), `escritorio/modo_seguro.py` (`faulthandler` en `fallos.log` + contador de 3 caídas), `escritorio/ventana.py`, `escritorio/principal.py` (sin Edge ni Chrome), `software/Inversor.pyw` (`10` §13) y `scripts/abrir_desarrollo.ps1`.
5. **Pruebas y cierre (B4):** `codigo/tests/integracion/escritorio/test_procesos_reales.py` (subprocesos reales con `--sin-ventana` y `INVERSOR_DATOS` temporal, verificación `arranque_ms <= 2500`), actualizar `test_escritorio.py` y `test_reemplazo.py`, correr comandos §5 E7a + `scripts\verificar.ps1`, escribir informe E7a y mergear `--ff-only` a `main`.
