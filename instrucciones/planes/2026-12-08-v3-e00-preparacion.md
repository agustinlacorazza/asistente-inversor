# Plan etapa E0 · Preparación, reglas y correcciones urgentes

**Rama:** `v3/e00-preparacion` (desde `main` en `7258ddb`)
**Referencias:** `00_LEEME_PRIMERO.md`, `03_backend.md`, `06_ia.md` §7.1, `11_calidad_y_pruebas.md` §2 y §9, `12_etapas_y_prompts.md` §3 (E0) y §4, `16_auditoria_y_contratos.md` D-01..D-05 y §5.

## Tareas
1. **Respaldo y bitácora:** respaldar `software/datos` y `software/informes` sin leerlos, crear `modo_autonomo.md`, `avance_v3.md`, `decisiones_autonomas.md` y este plan.
2. **ADR del cliente HTTP (`16` D-02) y reglas:** crear `ADR-001-cliente-http.md` y actualizar `03_backend.md` §2 fijando `httpx2` + `httpx2.MockTransport`; crear `AGENTS.md` (contenido exacto de `12` §4 + sección `Modo autónomo`), `CLAUDE.md` y `GEMINI.md` con `@AGENTS.md`, verificando que no se pierda ninguna regla del `CLAUDE.md` previo.
3. **Entorno `uv` y pruebas base:** agregar `.python-version` (`3.14`), actualizar `.gitignore` y `pyproject.toml`, crear `codigo/tests/conftest.py` (carpetas temporales, bloqueo de red salvo `127.0.0.1`, perfiles de Hypothesis), correr `uv sync` y confirmar las 218 pruebas base en `uv run pytest`.
4. **Corrección 1 (TDD) — Credenciales de Claude (`proveedores.py` + `app.js`):** escribir pruebas primero (`test_correccion_e0_claude_credenciales` y actualización de `test_claude_usa_clave_explicita_y_sin_clave_no_figura_listo`), confirmar que fallan, implementar `api_key`/`auth_token`/sesión `ant` sin argumentos y soporte en UI, y verificar que pasan.
5. **Corrección 2 (TDD) — Aporte de la proyección a 10 años (`pipeline.py`):** escribir `test_correccion_e0_proyeccion_usa_aporte_del_mes`, confirmar que falla, mover la lectura de `aporte_del_mes` antes de la proyección usando `aporte / datos["ccl"]`, y verificar que pasa.
6. **Prueba de humo (`scripts/humo_factibilidad.py`):** validar `pywebview` (cierre en 3 s), `keyring` (`WinVaultKeyring` explícito) y `pyinstaller` (importando `numpy`, `scipy`, `keyring`, `webview`) en `%TEMP%\inversor-humo\`. Bajar a `3.13` solo si alguna falla con `3.14`.
7. **Calidad, `scripts/verificar.ps1`, documentación y cierre:** correr `ruff format` y `ruff check`, crear `scripts/verificar.ps1` con `-Rapido`, actualizar `ESTADO.md` y `avance_v3.md`, completar este informe con evidencias y seguridad (`09` §12), correr `scripts\verificar.ps1` + comando E0 de `16` §5, y unir `v3/e00-preparacion` a `main` con `--ff-only`.

---

## Informe de la etapa E0

**Rama:** `v3/e00-preparacion` · **Commits:** 8 · **Pruebas:** antes 218 (`unittest`), ahora 220 (`pytest`, +11 subtests) + 7/7 JS (todas pasan)

### Qué se hizo
- Respaldo completo de `software/datos` y `software/informes` sin leer archivos en `D:\respaldo_inversor_20261208-1836`.
- `ADR-001` (`instrucciones/planes/ADR-001-cliente-http.md`) y actualización de `03_backend.md` §2 fijando `httpx2` (`>=2.12,<3`) como único cliente HTTP y `httpx2.MockTransport` para pruebas (verificado en PyPI: `anthropic 2.18.0`, `openai 3.66.0`, `google-genai 3.8.0`, `fastapi 0.165.2` usan `httpx2`, mientras `respx 0.23.1` exige `httpx`).
- `AGENTS.md` creado con el contenido exacto de `12_etapas_y_prompts.md` §4 más la sección `Modo autónomo`. `CLAUDE.md` y `GEMINI.md` apuntan a `@AGENTS.md`. Verificado contra el `CLAUDE.md` previo: se conservaron todas las reglas (código calcula/IA explica, `s/d` sin inventar, backtest previo, horario Buenos Aires, SQL centralizado, sin pisar corridas, fallo de fuente no detiene, TLS/privacidad, sin llamadas pagas sin permiso, sin órdenes sin confirmación, secretos cifrados fuera de git/logs/IA, `software/datos` e `informes` ignorados, textos web escapados).
- Entorno `uv 0.13.13` con Python `3.14.6` (`.python-version`, `pyproject.toml`, `uv.lock`) y `codigo/tests/conftest.py` (carpetas temporales, bloqueo de red saliente salvo loopback, perfiles Hypothesis `rapido` y `completo`).
- Corrección 1 (TDD): en `codigo/inversor/proveedores.py` y `software/web/app.js`, Claude diferencia clave en bóveda/`ANTHROPIC_API_KEY` (`api_key`), `ANTHROPIC_AUTH_TOKEN` (`auth_token`) y ausencia de ambos (`anthropic.Anthropic()` para sesión `ant`).
- Corrección 2 (TDD): en `codigo/inversor/pipeline.py`, la proyección a 10 años usa el `aporte_del_mes` cargado en la base (o el del perfil si no hay).
- Prueba de humo (`scripts/humo_factibilidad.py`): `pywebview`, `keyring` (`WinVaultKeyring` explícito) y `PyInstaller` con `numpy`, `scipy`, `keyring`, `webview` en Python `3.14.6`.
- Formato y lint base (`ruff format` + `ruff check` en `E, F, W, I`) y creación de `scripts/verificar.ps1` (con `-Rapido`).

### Evidencia por criterio de aceptación
| Criterio | Evidencia |
|---|---|
| `uv --version` responde; ADR HTTP escrito | `uv 0.13.13 (f213d1e48 2026-12-04 x86_64-pc-windows-msvc)` · `instrucciones/planes/ADR-001-cliente-http.md` |
| `scripts/humo_factibilidad.py` en 0 y credencial borrada | `resultado.json`: `{"python": "3.14.6", "ventana": "ok", "keyring": "ok", "empaquetado": "ok"}` · `keyring.get_password('InversorPrueba','humo') is None` → `LIMPIO` |
| Pruebas actuales + correcciones pasan en `pytest` | `uv run pytest`: `220 passed, 11 subtests passed in 88.02s` |
| Pruebas de correcciones fallan antes y pasan después | `8f069a9` (`test_correccion_e0_claude_credenciales` FAILED `ErrorIA`) → `b951268` (`1 passed`); `d8138c3` (`test_correccion_e0_proyeccion_usa_aporte_del_mes` FAILED `138.53 != 332.47`) → `b511a18` (`2 passed`) |
| `scripts/verificar.ps1` en verde | `scripts\verificar.ps1`: exit 0 en `95.37s` (`uv sync --frozen`, `ruff`, `pytest` 220/220, `pip-audit` 0 hallazgos, JS `7/7`) |
| `AGENTS.md` conserva reglas de `CLAUDE.md` previo | Revisión manual punto por punto confirmada (todas las reglas previas presentes en `AGENTS.md`) |
| `.venv\Scripts\pythonw.exe` tras `uv sync` | `Test-Path d:\trading\.venv\Scripts\pythonw.exe` → `True` (verificación visual con doble clic en escritorio anotada en pendientes para la persona) |

### Diferencias en pruebas de caracterización
No aplica (el golden master se crea en E1).

### Decisiones tomadas y apartamientos del protocolo
- Ningún cálculo financiero fuera de la Corrección 2 fue modificado.
- `pip-audit` reportó `0` vulnerabilidades conocidas (solo aviso esperado de paquete local editable `inversor` no listado en PyPI).

### Revisión de seguridad (09 §12)
- [x] ¿Se agregó algún punto de la API? No.
- [x] ¿Algún dato nuevo de afuera se muestra? No.
- [x] ¿Algún secreto nuevo? Solo credencial temporal `InversorPrueba/humo` borrada inmediatamente y verificada ausente; en `proveedores.py`, `auth_token` y `api_key` nunca se devuelven al navegador ni se escriben en logs.
- [x] ¿Algún dato nuevo sale hacia la IA o una fuente? No.
- [x] ¿Alguna tabla nueva histórica? No.
- [x] ¿Alguna dependencia nueva? Lista cerrada en `pyproject.toml` (`dev`), con `ADR-001` para fijar `httpx2` + `httpx2.MockTransport` en lugar de `httpx` + `respx`.
- [x] ¿Algún cambio en cabeceras, CSP o sesión? No; pruebas de seguridad existentes en `test_sistema.py` en verde.
- [x] ¿Alguna acción que mueva dinero o borre datos? No.
- [x] ¿Cambió algo del ejecutable / rutas? Solo `scripts/humo_factibilidad.py` en `%TEMP%\inversor-humo\`.
- [x] ¿Alguna migración nueva? No.
- [x] ¿Algún evento o telemetría nuevos? No.
- [x] ¿Algún proveedor o ruta de IA nueva? Solo soporte de `ANTHROPIC_AUTH_TOKEN` y sesión `ant` sin argumentos en `proveedores.py`.

### Lo que no se pudo verificar
- Doble clic manual en el ícono del escritorio para captura de usuario (verificado técnicamente `.venv\Scripts\pythonw.exe` y ventana `pywebview` en humo; anotado en `avance_v3.md`).

### Preguntas para la persona
Ninguna (modo autónomo).

