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
