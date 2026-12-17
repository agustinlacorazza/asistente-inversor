# Informe de etapa — E32: Estimación de Tiempo y Línea de Tiempo de la IA

- **Rama:** `v3/e32-progreso-ia` (creada desde `v3/e31-rediseno-interfaz` `9266b54`)
- **Alcance:** Fases 1, 2 y 3 juntas de `instrucciones/17_estimacion_tiempo_y_progreso_ia.md` (**C**), con las decisiones cerradas de la sección 9 y **0 migraciones SQLite nuevas**.

## Decisiones aplicadas
- **Sin GPU (`cpu_estandar`):** solo advertencia informativa (`advertencia_cpu`) sin modo rápido alternativo.
- **Modelos razonadores (`qwen3*`, `deepseek-r1*`):** nota corta informativa sobre su bloque interno de razonamiento frente a modelos directos (`gemma3`).
- **Persistencia sin migraciones nuevas:** reutilización de `llamadas_ia` (`listar_muestras_velocidad_ia`, `ultimo_uso_modelo_ia`) en `telemetria_repo.py` y almacenamiento del snapshot final de línea de tiempo vía evento `detalle` (`paso="linea_tiempo"`, `metricas.snapshot_json`), respetando el `CHECK` existente de `eventos_trabajo`.
- **Modularización de dominio:** `codigo/inversor/dominio/ia/modelos.py` + `estimador.py` para respetar el límite estricto de 400 líneas por módulo de dominio.

## Qué se implementó

### Backend (`codigo/inversor/`)
- **Dominio puro (`dominio/ia/modelos.py`, `dominio/ia/estimador.py`, `__init__.py`):**
  - Priors iniciales por hardware (`gpu_alta`, `gpu_media`, `cpu_estandar`, `nube`), calibración EWMA ($\alpha = 0{,}30$, $N_0 = 5$) excluyendo *cold start* y outliers, factor `<think>` para modelos razonadores, formateo anti-parpadeo (`formatear_rango_humano`: sin segundos exactos si supera 120 s, nunca `0 s` ni retroceso de barra) y `plazo_adaptativo_local`.
- **Adaptadores (`adaptadores/base/telemetria_repo.py`, `adaptador.py`, `adaptadores/ia/pasarela/pasarela.py`, `proveedores/fabrica.py`):**
  - Consultas de velocidad histórica y último uso sobre `llamadas_ia`.
  - Timeout adaptativo por perfil de hardware aplicado únicamente cuando `cand.nivel == Nivel.LOCAL`.
- **Aplicación (`aplicacion/estimacion_ia.py`, `observatorio_ia.py`, `analisis_ia.py`, `trabajos.py`):**
  - Armado de `PlanEjecucionIA` leyendo dossier/caché del Observatorio y telemetría previa, `RastreadorProgresoIA` en vivo con progreso ponderado, callbacks granulares por eje (`eje_completado_cb`) y reconstrucción de `linea_tiempo` persistida para el detalle del trabajo.
- **API (`api/esquemas/ia.py`, `api/rutas/ia.py`, `api/esquemas/trabajos.py`, `api/rutas/trabajos.py`, `dependencias.py`, `servidor.py`):**
  - `GET /api/v1/ia/estimacion`, campos opcionales ponderados/ETA en `DatosIAAvance` y `linea_tiempo` tipada en `TrabajoDetalleAPI`. Regenerados `codigo/openapi.json` e `interfaz/src/api/esquema.d.ts`.

### Interfaz (`interfaz/src/`)
- `LineaTiempoIA.tsx`: etapas ordenadas (`hecha`, `en_curso`, `pendiente`, `fallida`, `omitida`) con duración real o estimada y barra ponderada (`progressbar` accesible).
- `PanelGenerarInforme.tsx`: banda pre-corrida `P50–P85`, origen (`Calibrado en tu equipo` vs `Estimación inicial por perfil`), desglose de llamadas/caché, advertencia sin GPU y nota de razonamiento.
- `TarjetaProgreso.tsx` y `trabajos.tsx`: progreso ponderado monótono, ETA humano sin segundos exactos en tiempos largos y lista compacta de etapas en vivo.
- `Actividad.tsx`: visualización de `LineaTiempoIA` al consultar el detalle de un trabajo.

## Verificación
- `scripts\verificar.ps1`: **12/12 OK** (`435.59s`).
  - `pytest`: `656 passed, 1 skipped, 1 deselected` (incluye `test_estimador_ia.py`, `test_estimador_ia_prop.py` con Hypothesis, `test_estimacion_ia_api.py`, `test_arquitectura.py` y `test_nucleo.py`).
  - `lint-imports`: `6 kept, 0 broken`.
  - `interfaz verificar`: `tsc`, `eslint`, `prettier`, Vitest `9/9` archivos (`47/47` tests).
  - `Playwright`: `9/9` (`a11y`, `e2e`, `visual`).
  - `validar_paleta.py`: OK en claro y oscuro.
