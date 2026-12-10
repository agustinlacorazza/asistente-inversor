# Plan · E27 · Pensador, crítico, tesis y grafo integrado (Observatorio económico)

Rama: `v3/e27-pensador-critico-grafo` (desde `main` en `f14c597`).
Protocolo: `instrucciones/15_observatorio_economico/` (`03` §10–§11; `04` §1–§3; `05` T42–T45, §6; `06` §1, §2.4, §3 `tesis`; `07` E27).

## Decisiones aplicadas

Registradas en `instrucciones/planes/decisiones_autonomas.md` bajo «Observatorio económico (E24–E30)»:

- "Material del Observatorio" para habilitar pensador/crítico = al menos un hecho válido tras correr los lectores (más estricto que la redacción de la especificación), para no exponer el golden `08` a invocar `entregar_tesis`/`revisar_tesis` contra el cliente simulado.
- Rutas `pensador`/`critico_tesis` en `ia.json`: `"modelo": "principal"`, mismo orden de proveedores que `lector_noticias`.
- Reparación dedicada (además de la genérica JSON/Pydantic) para la regla "escenarios sin la forma exigida" (no son exactamente `base`/`favorable`/`adverso`, o `base` no es `mas_probable`).
- `contradice_tesis` es un campo informativo en cada ajuste, nunca bloqueante ni recortador.
- Título genérico `vision: "8. Visión económica"` en `SeccionInforme.tsx` (la pantalla dedicada del Observatorio es E29).
- `interfaz/src/api/esquema.d.ts` no se regeneró (ver nota abajo); `codigo/openapi.json` sí quedó al día.

## Tareas (TDD primero)

| # | Tarea | Entregables principales | Pruebas |
|---|---|---|---|
| 1 | Migración `15` (`tesis` + ensanche `secciones_ia`) | `adaptadores/base/migraciones.py` | `test_migracion_tesis_observatorio.py` |
| 2 | Dominio puro de validación de tesis | `dominio/observatorio/tesis.py` | `test_tesis_dominio_noticias.py` (9 casos) |
| 3 | Persistencia de tesis | `observatorio_repo.py` (`guardar_tesis`/`leer_tesis_de_analisis`/`leer_ultima_tesis`) | `test_tesis_repo_observatorio.py` (3 casos) |
| 4 | Pensador, crítico y orquestación | `aplicacion/observatorio_ia.py` (`pensar_sobre_dossier`, `limpiar_textos_tesis`) | `test_pensador_critico_noticias.py` (11 casos) |
| 5 | Grafo integrado, sección `vision`, coherencia estratega-tesis | `aplicacion/analisis_ia.py`, `api/esquemas/informes.py`, `api/dependencias.py` | `test_agentes.py`, `test_api_v1.py`, golden `08` |
| 6 | Cierre E27, golden, capturas, `verificar.ps1` y merge a `main` | docs (`ESTADO.md`, `avance_v3.md`, este informe) | `scripts\verificar.ps1` completo |

## Informe de la etapa E27

**Estado:** Completada y unida a `main` (`git merge --ff-only`).

### Qué se construyó

- **Migración `15`:** tabla `tesis` (`STRICT`, append-only, `analisis_id UNIQUE`) y ensanche de `secciones_ia` (`seccion` admite `'vision'`, `estado` admite `'parcial'`).
- **Dominio (`dominio/observatorio/tesis.py`):** `validar_estructura_tesis()`, puro — exige exactamente un escenario `base`/`favorable`/`adverso`, `base` con `verosimilitud == "mas_probable"`, descarta señales sobre series inexistentes e implicancias de clase repetida dentro de un mismo escenario.
- **Persistencia:** `guardar_tesis`, `leer_tesis_de_analisis`, `leer_ultima_tesis` en `observatorio_repo.py`.
- **Pensador y crítico (`aplicacion/observatorio_ia.py`):** `SISTEMA_PENSADOR`/`SISTEMA_CRITICO` versionados; `pensar_sobre_dossier()` llama al pensador, valida la estructura (con una reparación dedicada para la regla de escenarios), llama al crítico (nunca rompe el flujo si falla), aplica una corrección del pensador si el veredicto es `observar`, y limpia los textos con `completar_con_notas()` descartando argumentos (`a_favor`/`en_contra`) sin marca ni referencia a un hecho.
- **Grafo integrado (`aplicacion/analisis_ia.py`):** `_correr_observatorio()` (lectores → pensador → crítico) corre en el mismo `ThreadPoolExecutor` que los 4 analistas y `explicar_planes`. La sección `vision` se registra siempre (`no_disponible` si el Observatorio está apagado, sin dossier, sin hechos válidos o si el pensador falló del todo; `lista`/`parcial` con la tesis limpia en caso contrario). El estratega recibe la tesis compacta, descarta (no recorta) ajustes sin evidencia citada cuando hay tesis, y cada ajuste lleva `contradice_tesis: bool` informativo. El revisor de riesgo recibe el escenario adverso cuando existe.
- **API:** `AjusteAPI.contradice_tesis`, `SeccionAPI.estado` admite `'parcial'`, `AnalisisResumenAPI.secciones_total: Literal[8]`; `api/dependencias.py::correr_analisis_ia` pasa `repo_obs=observatorio_repo`, conectando la sección `vision` de punta a punta en la app real.
- **Interfaz:** `SeccionInforme.tsx` suma el título genérico `"8. Visión económica"` para la nueva sección (la pantalla dedicada es E29).

### Verificación final

- `uv run pytest codigo/tests -q` → `568 passed, 1 skipped, 1 deselected` (incluye golden).
- Golden: solo `08_corrida_ia_simulada.json` difiere, y únicamente en los 6 campos autorizados por `15/05`§6 (`huella_foto`, `huella_textos`, `secciones.len` 7→8, `secciones_total` 7→8, `contradice_tesis: false` en dos ajustes nuevos); `01..07` y `09` en `0` diferencias.
- `scripts\verificar.ps1` completo (12 pasos, `359.78s`): `uv sync`, `ruff format`/`check`, `mypy`, `lint-imports`, `pytest`, `pip-audit`, `OpenAPI`, `interfaz verificación`, `interfaz build`, `Playwright` (a11y + e2e + visual, `6/6`), `npm audit`, `validar_paleta.py` — los 12 en `OK`.
- Capturas visuales regeneradas de forma dirigida (no con `--update-snapshots=all`, que reescribe cualquier captura sin cambios reales): las 8 que efectivamente cambian por la 8va sección (`este-mes-*` × 4 tamaños/temas) y por las 2 filas nuevas `pensador`/`critico_tesis` en "Rutas de respaldo por tarea" (`sistema-ia-*` × 4); el resto de `visual.spec.ts-snapshots/` quedó intacto.

### Pendientes humanos de E27

- Con clave real o Ollama activo, correr una tesis en vivo cuando esté conectado (E30) para revisar la calidad del pensador y el crítico sobre dossiers reales.

### Nota: `esquema.d.ts` no regenerado

`codigo/openapi.json` quedó regenerado y verificado (`scripts/exportar_openapi.py --verificar` en verde). `interfaz/src/api/esquema.d.ts` no se tocó: la versión instalada de `openapi-typescript` reformatea el archivo completo (~11.000 líneas de diff) por una diferencia de versión de la herramienta, no por el cambio real. Ningún paso de `scripts/verificar.ps1` ni la build de `interfaz` dependen de que este archivo esté sincronizado. Queda para E29 (detalle en `decisiones_autonomas.md`).
