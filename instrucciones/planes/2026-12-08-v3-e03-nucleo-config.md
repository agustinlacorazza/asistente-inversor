# Plan etapa E3 · Configuración tipada, núcleo y monedas

**Rama:** `v3/e03-nucleo-config` (desde `main` en `dfc442f`)
**Referencias:** `03_backend.md` §5 y §6, `05_motor_financiero.md` §1, `07_frontend.md` §7, `12_etapas_y_prompts.md` §3 (E3), `16_auditoria_y_contratos.md` §5 (fila E3).

## Objetivo
Dar tipado estricto (`mypy --strict`) a `inversor.nucleo` e `inversor.config`, incorporar `tzdata` + `ZoneInfo("America/Argentina/Buenos_Aires")`, definir los tipos de dinero (`Monto`, `TipoDeCambio` con `Decimal`) y `Procedencia`, modelar toda la configuración con Pydantic v2 + esquemas JSON exportados, compartir tabla de casos de formato es-AR y manejar errores de configuración en CLI con código de salida `2` sin traza de Python, manteniendo el golden master en **0 diferencias**.

## Tareas (TDD)
1. **Dependencias y herramientas (`pyproject.toml` + `uv.lock`):** mover `pydantic` a runtime, agregar `tzdata` y habilitar `plugins = ["pydantic.mypy"]`.
2. **Pruebas primero:**
   - `codigo/tests/datos_sinteticos/formato_casos.json`: tabla compartida es-AR (`num`, `pct`, `pesos`, `dolares`, `variacion_pct`, `puntos_porcentuales`, `grande`, `fecha_corta`, `fecha_numerica`, `mes_anio`).
   - `codigo/tests/unidad/nucleo/test_nucleo.py`: fechas con `ZoneInfo` y reloj inyectable, aritmética de `Monto`/`TipoDeCambio` con `Decimal` (`ROUND_HALF_EVEN`/`ROUND_DOWN` y rechazo de monedas distintas), `Procedencia`/`Dato`, formato es-AR contra `formato_casos.json`, `huella_json`/`huella_codigo`, y guardia contra `datetime.now()` fuera de `nucleo/fechas.py` y `adaptadores/`.
   - `codigo/tests/unidad/config/test_config_modelos.py`: validación estricta de `Perfil` (incluidas `bonos`, `pesos`, `backtest`, `proyecciones`), `Universo`, `CronogramaBonos`, `ConfigPlanes`, descarte de `_nota`, errores en español (`archivo → campo: ...`), superposición y migración.
   - `codigo/tests/integracion/test_cli_errores.py`: CLI ante configuración inválida termina con código `2` y mensaje en español sin traza (`Traceback`).
3. **`nucleo/` tipado estricto (`mypy --strict`):** `errores.py`, `rutas.py`, `fechas.py`, `procedencia.py`, `dinero.py`, `formato.py`, `huella.py`; eliminar `datetime.now()` de `aplicacion/corrida_mensual.py`.
4. **`config/` tipado estricto (`mypy --strict`):** `modelos.py`, `migraciones.py`, `carga.py`, `validacion.py`; exportar esquemas JSON a `codigo/config/esquemas/*.schema.json`; capturar `ErrorConfiguracion` en `__main__.py`.
5. **Verificación y cierre:** `uv run mypy codigo/inversor/nucleo codigo/inversor/config`, `uv run pytest codigo/tests/unidad/config codigo/tests/integracion/test_cli_errores.py`, `uv run pytest -m golden` (0 diferencias), `scripts\verificar.ps1`, informe + `ESTADO.md` + `avance_v3.md` y merge `--ff-only` a `main`.
