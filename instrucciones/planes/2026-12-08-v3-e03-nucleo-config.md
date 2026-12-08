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


## Informe de la etapa E3

### Qué quedó implementado
- **`codigo/inversor/nucleo/` (`mypy --strict` en verde):**
  - `errores.py`: jerarquía única `ErrorInversor` (`ErrorDatos`, `ErrorFuente`, `ErrorConfiguracion(ErrorInversor, ValueError)`, `ErrorIA`, `ErrorSecretos`, `ErrorBroker`, `LimiteViolado`, `Conflicto`).
  - `procedencia.py`: `Procedencia` y `Dato[T]` inmutables (`frozen=True, slots=True`).
  - `dinero.py`: `Moneda` (`ARS`/`USD`), `Cambio` (`ccl`/`mep`/`oficial`), `Monto` en `Decimal` (no mezcla monedas, `mostrar()` con `ROUND_HALF_EVEN`, `redondear_abajo()` con `ROUND_DOWN`), `TipoDeCambio` y `cantidad_lotes()` (`ROUND_DOWN`).
  - `fechas.py`: `ZONA = ZoneInfo("America/Argentina/Buenos_Aires")` con `tzdata`, `Reloj` Protocol y `RelojSistema`, `ahora_utc`, `ahora_ba`, `hoy_ba`, `dias_habiles` (excluyendo fines de semana y feriados). Se eliminó `datetime.now()` de `aplicacion/corrida_mensual.py`.
  - `formato.py`: tabla compartida `codigo/tests/datos_sinteticos/formato_casos.json` y funciones `numero_es`, `pesos`, `dolares`, `variacion_pct`, `puntos_porcentuales`, `grande`, `fecha_corta`, `fecha_numerica`, `mes_anio` (manteniendo compatibilidad de `num`/`pct` con el golden y devolviendo `"s/d"` para `None`/NaN/Inf).
  - `huella.py`: `huella_json` (SHA-256 canónico) y `huella_codigo` tipado con opción `incluir_web`.
  - `rutas.py`: rutas tipadas `Path` (preservando mutabilidad en pruebas).
- **`codigo/inversor/config/` (`mypy --strict` + `pydantic.mypy` en verde):**
  - `modelos.py`: modelos Pydantic v2 (`Universo`, `CronogramaBonos`, `Perfil`, `ConfigPlanes`) con `extra="forbid"`, descarte recursivo de claves `_*` (como `_nota`), rechazo de booleanos en campos numéricos y traducción de errores al español (`archivo → campo: motivo`).
  - `migraciones.py`: `VERSION_ACTUAL = 1` y `migrar_config`.
  - `validacion.py` y `carga.py`: `validar_perfil` completo (incluye `bonos`, `pesos`, `backtest`, `proyecciones`, `ia`), `validar_planes`, `validar_todo`, `cargar_perfil_estricto`, `cargar_universo`, `cargar_bonos`, `cargar_planes_estricto` y `exportar_esquemas`.
  - Esquemas JSON exportados en `codigo/config/esquemas/{perfil,universo,bonos,planes}.schema.json`.
  - `__main__.py`: captura `ErrorConfiguracion`, imprime mensaje claro sin traza en `stderr` y devuelve código `2`.

### Compatibilidad con configuración de ejemplo y de la persona
- `validacion.validar_todo()` sobre `codigo/config/{perfil,universo,bonos,planes}.json` devolvió `[]` (0 errores).
- No se leyeron ni modificaron `software/datos/`, `software/informes/` ni `%APPDATA%\Inversor\`. Si al abrir con sus archivos reales `perfil_usuario.json` o `planes_usuario.json` contuvieran claves mal escritas o valores fuera de rango en secciones antes no validadas (`bonos`, `pesos`, `backtest`, `proyecciones`, `escenarios_pesos`, `nivel_cvar`), ahora recibirás el nombre exacto de archivo y campo en español y código de salida `2` en CLI.

### Seguridad (`09_seguridad.md` §12)
- Sin secretos ni credenciales en código, esquemas ni mensajes de error.
- Validación estricta en frontera de configuración (`extra="forbid"`, límites finitos, sin booleanos en numéricos).
- AST check confirma cero llamadas a `datetime.now()` y cero `timedelta(hours=-3)` fuera de `nucleo/fechas.py` y `adaptadores/`.

### Verificación ejecutada
- `uv run mypy codigo/inversor/nucleo codigo/inversor/config` → `Success: no issues found in 13 source files` (exit `0`).
- `uv run pytest codigo/tests/unidad/config codigo/tests/integracion/test_cli_errores.py` → `9 passed` (exit `0`).
- `uv run pytest -m golden` → `8 passed` con **0 diferencias** (exit `0`).
- `scripts\verificar.ps1` → `0`: `[1] uv sync --frozen`, `[2] ruff`, `[3] mypy` (`13` archivos), `[4] lint-imports` (`5 kept, 0 broken`), `[5] pytest` (`253 passed, 11 subtests passed`), `[6] pip-audit` (`0` hallazgos), `[8L] JS` (`7/7`).
