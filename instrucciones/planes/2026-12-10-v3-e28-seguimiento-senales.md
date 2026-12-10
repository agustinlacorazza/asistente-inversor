# Plan · E28 · Seguimiento de señales (Observatorio económico)

Rama: `v3/e28-seguimiento-senales` (desde `main` en `a0338af`, cierre de E27).
Protocolo: `instrucciones/15_observatorio_economico/` (`04` §5; `05` T48, S-45, §5.5; `06` §2.3, §3 `M-O3`;
`07` E28; `13/04` §9).

## Decisiones aplicadas

Registradas en `instrucciones/planes/decisiones_autonomas.md` bajo «Observatorio económico (E24–E30)»:

- `guardar_tesis` inserta las señales en `senales` en la misma transacción cuando la tabla ya existe (desde
  E28 en adelante); la migración `16` solo hace falta para las tesis guardadas en E27, antes de que `M-O3`
  existiera, y es idempotente por `(tesis_id, codigo)`.
- Ventanas de σ: una por cada punto ya conocido en `fecha_tesis` que termina antes de `fecha_tesis` (no por
  cada día calendario), ya que las series no tienen frecuencia diaria garantizada; es la lectura natural de
  "ventanas móviles" sobre una serie con muestreo irregular.
- Para series `tipo="rel"`, un valor `<= 0` en inicio o fin (o en una ventana de σ) descarta esa ventana o el
  resultado entero (`sin_datos`) en vez de romper con `math.log` de un número no positivo.
- El resumen de "pocas observaciones" cuenta como "evaluadas" solo `cumplida`/`no_cumplida` (no `sin_datos`),
  y por escenario exige al menos 2 evaluadas para entrar al cálculo de proporción; un empate en la proporción
  máxima no elige "escenario más parecido" (devuelve `None`) en vez de desempatar arbitrariamente.

## Tareas (TDD primero)

| # | Tarea | Entregables principales | Pruebas |
|---|---|---|---|
| 1 | Dominio puro de seguimiento | `dominio/observatorio/seguimiento.py` (`evaluar_senal`, `tablero_aciertos`, `version_metodo`, `serie_real_de_clave_tesis`) | `test_seguimiento_senales.py` (10 casos, incl. propiedad Hypothesis) |
| 2 | Migración `16` (M-O3) y copia idempotente | `adaptadores/base/migraciones.py`, `adaptadores/base/conexion.py` | `test_senales_repo_observatorio.py` |
| 3 | Persistencia de señales y evaluaciones | `observatorio_repo.py` (`_insertar_senales`, `migrar_senales_desde_tesis`, `listar_senales_pendientes`, `guardar_evaluacion_senal`, `listar_evaluaciones_con_senal`); `guardar_tesis` ahora también guarda señales | `test_senales_repo_observatorio.py` (6 casos) |
| 4 | Orquestación de aplicación | `aplicacion/observatorio.py::evaluar_senales_vencidas` | `test_seguimiento_aplicacion_noticias.py` (2 casos) |
| 5 | Gancho en la corrida mensual, DI y CLI | `aplicacion/corrida_mensual.py` (`evaluar_seguimiento_fn`), `api/dependencias.py` (`evaluar_seguimiento_ahora`, `_evaluar_seguimiento_de_corrida`), `__main__.py` (`noticias seguimiento`) | `test_cli_noticias.py` (1 caso nuevo) |
| 6 | Marcas `{{seg.<codigo>.cambio}}` para el pensador | `aplicacion/analisis_ia.py::_marcas_seguimiento` | `test_pensador_critico_noticias.py` (2 casos nuevos) |
| 7 | Cierre E28, golden, `verificar.ps1` y merge a `main` | docs (`ESTADO.md`, `avance_v3.md`, este informe) | `scripts\verificar.ps1` completo |

## Informe de la etapa E28

**Estado:** Completada y unida a `main` (`git merge --ff-only`).

### Qué se construyó

- **Dominio (`dominio/observatorio/seguimiento.py`):** `evaluar_senal()` calcula `inicio`/`fin` con
  `disponible_en()` (sin mirar el futuro) y `σ` con ventanas de `plazo_dias` que terminan antes de
  `fecha_tesis`, sobre datos ya publicados en esa fecha; compara `|cambio|` contra `k[magnitud] * σ` para
  decidir `cumplida`/`no_cumplida`, o `sin_datos` si falta inicio, fin o hay menos de `ventanas_minimas`
  ventanas válidas. `serie_real_de_clave_tesis()` traduce `ar.<clave>`/`mundo.<clave>` (claves de
  `SenalPropuesta`) al par `(serie_real, tipo)` del tablero (`dominio/mercado/tablero.py::INDICADORES`).
  `tablero_aciertos()` resume por escenario sin tocar rutas, pesos ni bandas, y marca "pocas observaciones"
  con menos de 20 evaluaciones medibles. `version_metodo()` sigue el patrón de `version_clasificador()`
  (SHA-256 de la configuración, 16 hex).
- **Migración `16` (M-O3):** tablas `senales` y `evaluaciones_senal` (`STRICT`, append-only, con los
  `UNIQUE` y `CHECK` del contrato), más `migrar_senales_desde_tesis()` —llamada una sola vez desde
  `conexion.py::_migrar`— que copia idempotentemente las señales que quedaron solo en
  `tesis.contenido_json` durante E27 (antes de que esta tabla existiera).
- **Persistencia (`observatorio_repo.py`):** `guardar_tesis()` ahora también inserta las señales de la tesis
  en `senales` (si la tabla ya existe), con `codigo` `S1..Sn` y `vence = fecha_tesis + plazo_dias`.
  `listar_senales_pendientes()` filtra por `vence <= fecha_corrida` sin evaluación con la `version_metodo`
  vigente. `guardar_evaluacion_senal()` es idempotente por `(senal_id, version_metodo)`: una reevaluación con
  la misma versión no duplica, y otra versión agrega sin pisar la anterior.
- **Aplicación (`observatorio.py::evaluar_senales_vencidas`):** orquesta todo lo anterior con el repositorio
  de mercado inyectado (`repo.leer_serie`, `repo.leer_feriados()`), usando `config("universo").get(
  "publicacion")` para los rezagos, igual que `aplicacion/mercado.py::backtest_correr`.
- **Corrida mensual y CLI:** nuevo gancho `evaluar_seguimiento_fn` en `corrida_mensual.mensual()`, llamado
  justo después de `preparar_dossier_fn` (no bloqueante, mismo estilo de aviso que los otros ganchos); DI en
  `api/dependencias.py` (`evaluar_seguimiento_ahora`, wireado en `corrida_mensual_adaptadores()`); comando
  `inversor noticias seguimiento [--corrida AAAA-MM-DD] [--json]`.
- **Pensador:** `analisis_ia.py::_marcas_seguimiento()` construye `{{seg.<codigo>.cambio}}` a partir de las
  evaluaciones de la tesis anterior (texto `"<resultado> (±N.Nσ)"` cuando hay `cambio_en_sigmas`, o solo el
  resultado si no); se mezcla con las marcas comunes solo en una copia local pasada a
  `pensar_sobre_dossier()`, para no mutar el diccionario `disponibles` compartido con los analistas que
  corren en paralelo.

### Verificación final

- `uv run pytest codigo/tests -k "seguimiento or senales or aciertos or migracion" --hypothesis-profile=completo`
  (comando propio de la etapa, `15/07` E28) → en verde.
- `uv run pytest codigo/tests -q` completo → `589 passed, 1 skipped, 1 deselected` (568 de E27 + 21 nuevas:
  10 en `test_seguimiento_senales.py`, 6 en `test_senales_repo_observatorio.py`, 2 en
  `test_seguimiento_aplicacion_noticias.py`, 1 en `test_cli_noticias.py`, 2 en `test_pensador_critico_noticias.py`).
- Golden: `codigo/tests/golden/` sin diferencias (`git status` limpio) — esta etapa no autoriza ni produce
  ningún cambio de golden, a diferencia de E27.
- `scripts\verificar.ps1` completo (12 pasos, `367.31s`): `uv sync`, `ruff format`/`check`, `mypy`,
  `lint-imports` (`6 kept, 0 broken`), `pytest`, `pip-audit`, `OpenAPI`, `interfaz verificación`, `interfaz
  build`, `Playwright` (a11y + e2e + visual, `6/6`, **sin** diferencias de capturas — esta etapa no toca la
  interfaz), `npm audit`, `validar_paleta.py` — los 12 en `OK`.
- `codigo/openapi.json` e `interfaz/e2e/visual.spec.ts-snapshots/` sin cambios (`git status` limpio):
  coherente con que E28 es código de backend/CLI puro, sin superficie nueva de API ni de interfaz (eso es
  E29).

### Pendientes humanos de E28

- Con datos de mercado reales (no sintéticos) y tesis reales del pensador, revisar si `ventanas_minimas=24`
  y los umbrales `k` por defecto (`config/observatorio.json`) dan resultados razonables; por ahora son los
  valores ya definidos en E24 sin ajuste histórico propio de esta etapa.
