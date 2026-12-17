# Punto de control para retomar Inversor v4 (E31 cerrado, E32 WIP)

- **Fecha de corte:** 2026-12-16 23:58 (`America/Argentina/Buenos_Aires`)
- **Estado de ramas:**
  - `main`: **intacta** en `77aca27` (no se unió nada todavía).
  - `v3/e31-rediseno-interfaz`: **cerrada** en commit `9266b54`. Paso 0 y Paso 1 (Fase 2 de `A`) terminados con `scripts\verificar.ps1` en `12/12 OK` (`646 passed` en pytest, `44/44` en Vitest, `9/9` en Playwright, `validar_paleta.py` OK).
  - `v3/e32-progreso-ia`: creada desde `9266b54`; guarda un checkpoint limpio y verificado del trabajo en curso (E32: estimación de tiempo y línea de tiempo de la IA).

---

## 1. Qué ya quedó hecho y verificado en `v3/e32-progreso-ia`

Siguiendo `C` (`instrucciones/17_estimacion_tiempo_y_progreso_ia.md`) con las decisiones aprobadas de la sección 9 (sin GPU: solo advertencia sin modo rápido; nota corta para modelos razonadores `qwen3*` / `deepseek-r1*`; las 3 fases juntas y **0 migraciones SQLite nuevas**):

1. **Dominio puro (`codigo/inversor/dominio/ia/estimador.py` y `__init__.py`)** — Cero E/S, cero `sqlite3`, cero imports de `adaptadores` ni `aplicacion`, respetando todos los contratos de `lint-imports`:
   - Dataclasses: `PasoPlanIA`, `PlanEjecucionIA`, `MuestraVelocidadIA`, `EtapaLineaTiempo`, `EstimacionTiempoIA`, `ProgresoVivoIA`.
   - Priors iniciales por hardware (`gpu_alta`, `gpu_media`, `cpu_estandar`, `nube`; `normalizar_perfil_hardware` normaliza `"cpu_16gb"` a `"cpu_estandar"` para alinear con `EstadoLocalAPI`).
   - Calibración EWMA ($\alpha = 0{,}30$, $N_0 = 5$) sobre las últimas 30 muestras válidas excluyendo *cold start* y outliers, factor `<think>` para modelos razonadores (`qwen3*`, `deepseek-r1*`), formateo anti-parpadeo (`formatear_rango_humano`: nunca segundos exactos cuando faltan más de 2 minutos ni se congela en `0 s`).
   - `estimar_duracion_plan`, `recalcular_eta_vivo` y `plazo_adaptativo_local` (`gpu_alta: x1.6` tope `240s`, `gpu_media: x2.0` tope `240s`, `cpu_estandar: x3.0` tope `270s`).
2. **Telemetría reutilizando `llamadas_ia` (0 migraciones nuevas)**:
   - `codigo/inversor/adaptadores/base/telemetria_repo.py`: `listar_muestras_velocidad_ia` y `ultimo_uso_modelo_ia`.
   - `codigo/inversor/adaptadores/base/adaptador.py`: métodos expuestos en `RepositorioSQLite`.
3. **Timeout adaptativo solo para Ollama local**:
   - `codigo/inversor/adaptadores/ia/pasarela/pasarela.py` y `codigo/inversor/adaptadores/ia/proveedores/fabrica.py`: parámetro `perfil_hw_local` en `PasarelaUnificada` y `construir_pasarela` ampliando `plazo_fin_cand` y `tope_llamada` únicamente cuando `cand.nivel == Nivel.LOCAL` (nube queda intacta).
4. **Capa de aplicación (`codigo/inversor/aplicacion/estimacion_ia.py`)**:
   - `construir_plan_ejecucion` y `estimar_analisis_ia` (arma el plan leyendo dossier/caché del Observatorio sin llamar a la IA ni importar adaptadores de IA).
   - `RastreadorProgresoIA` (thread-safe: calcula progreso ponderado, ETA recalculado y etapas ordenadas en vivo).
   - `reconstruir_linea_tiempo_trabajo` (reconstruye la línea de tiempo persistida para el detalle del trabajo desde `eventos_trabajo`).
5. **Pruebas TDD escritas y pasando**:
   - `codigo/tests/unidad/test_estimador_ia.py`
   - `codigo/tests/propiedades/test_estimador_ia_prop.py` (Hypothesis: monotonía de pasos y velocidad).

---

## 2. Qué falta para cerrar `v3/e32-progreso-ia` (PASO 2)

Retomar directamente desde el cableado del backend y la interfaz:

1. **Observatorio y análisis IA:**
   - `codigo/inversor/aplicacion/observatorio_ia.py`: agregar `import time` y callback opcional `eje_completado_cb` en `leer_dossier_con_lectores` para notificar cada eje apenas termina (tanto caché como inferencia nueva).
   - `codigo/inversor/aplicacion/analisis_ia.py`: aceptar `perfil_hw: str | None = None`, instanciar `RastreadorProgresoIA` al iniciar `ejecutar(...)` y emitir:
     - En vivo: `avisar(tipo="ia_avance", ...)` al completar planes, cada lector, analistas, visión, propuesta y redacción (con `progreso_ponderado`, `eta_p50_segundos`, `eta_p85_segundos`, `etiqueta_eta`, `detalle_subpaso` y `etapas`).
     - Persistido para detalle de trabajo: `avisar(tipo="detalle", paso="linea_tiempo", datos={"texto": ..., "avance": ..., "metricas": {"snapshot_json": json.dumps(snap, ensure_ascii=False)}})` al arrancar, cerrar etapas clave y al finalizar.
2. **Gestor de trabajos y dependencias:**
   - `codigo/inversor/aplicacion/trabajos.py`: ampliar `ContextoTrabajo.ia_avance` para aceptar los campos de E32 y guardar progreso ponderado + `linea_tiempo` en `_estado_vivo`; en `leer_trabajo_con_progreso` devolver `linea_tiempo` (viva en memoria o reconstruida vía `reconstruir_linea_tiempo_trabajo(eventos)`).
   - `codigo/inversor/api/servidor.py` y `codigo/inversor/api/dependencias.py`: pasar `perfil_hw_local` desde `GESTOR_LOCAL` al construir la pasarela para corrida local, reenviar `metricas` en `ctx.detalle(...)` y reenviar eventos `ia_avance` en `avisar(...)`.
3. **Esquemas, endpoints y tipos OpenAPI:**
   - `codigo/inversor/api/esquemas/ia.py` y `codigo/inversor/api/rutas/ia.py`: crear `EstimacionIAAPI` y endpoint `GET /api/v1/ia/estimacion` (`corrida_id`, `proveedor`, `modelo`, `reutilizar_analistas`, `forzar`).
   - `codigo/inversor/api/esquemas/trabajos.py` y `codigo/inversor/api/rutas/trabajos.py`: agregar `EtapaLineaTiempoAPI`, `LineaTiempoIAAPI`, campos opcionales (`default=None`) en `DatosIAAvance`, y `linea_tiempo: LineaTiempoIAAPI | None = None` en `TrabajoDetalleAPI`.
   - Regenerar contratos:
     - `uv run python scripts/exportar_openapi.py`
     - `npm --prefix interfaz run openapi:tipos`
4. **Interfaz (`interfaz/src/`):**
   - `interfaz/src/dominio/LineaTiempoIA.tsx`: muestra etapas ordenadas (`hecha`, `en_curso`, `pendiente`, `fallida`, `omitida`) con duración real (si terminó) o estimada, sin segundos exactos cuando falta >2 min y sin congelarse en 0.
   - `interfaz/src/pantallas/PanelGenerarInforme.tsx`: consultar `GET /api/v1/ia/estimacion` al abrir/cambiar proveedor, modelo o modo; mostrar banda `P50–P85`, origen (`calibrado` vs `prior_hardware`), desglose de pasos/caché, advertencia si `cpu_estandar` (sin modo rápido) y nota corta si modelo razonador (`qwen3`/`deepseek-r1`).
   - `interfaz/src/funciones/trabajos.tsx` y `interfaz/src/dominio/TarjetaProgreso.tsx`: consumir `progreso_ponderado`, `etiqueta_eta` y `etapas`, manteniendo la tarjeta montada y el latido fresco.
   - `interfaz/src/pantallas/Actividad.tsx`: renderizar `LineaTiempoIA` en el detalle del trabajo cuando `detalleQuery.data?.linea_tiempo` esté presente.
   - Textos nuevos centralizados en `interfaz/src/textos/index.ts`.
5. **Pruebas y cierre de E32:**
   - Tests de integración (`codigo/tests/integracion/test_estimacion_ia_api.py`) y Vitest (`dominio.test.tsx`, `PanelGenerarInforme.test.tsx`, `trabajos.test.tsx`).
   - Correr `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1` en `0`.
   - Si cambiaron capturas visuales, regenerar `--project=visual --update-snapshots`, revisarlas una por una y restaurar `capturas_e9`, `capturas_e10`, `tsconfig.tsbuildinfo` y `software/web/`.
   - Escribir `instrucciones/planes/2026-12-16-v3-e32-progreso-ia.md`, actualizar `avance_v4.md` y commitear en `v3/e32-progreso-ia`.

---

## 3. Lo que sigue después de E32 (PASO 3 y PASO 4)

- **PASO 3 (`v4/f01-fundaciones` a `v4/f08-cierre`, encadenadas desde `v3/e32-progreso-ia`)**:
  - Seguir fase por fase `instrucciones/19_v4_estado_del_arte/SPEC_V4_ESTADO_DEL_ARTE.md` (**B**) manteniendo `A` en claro y oscuro y las plantillas de `A §3.8`.
  - Mantener `LineaTiempoIA` en `"Decidir hoy"` y `"Preguntale a la IA"`.
  - Migraciones SQLite secuenciales exactas: `17` (Fase 2), `18` (Fase 6 — checklist manual `entorno='manual'` únicamente, **cero PPI**), `19` y `20` (Fase 7).
  - En Fase 5 aprovechar para corregir el bug `[object Object] → [object Object]` en `"Rutas de respaldo por tarea"` dentro de `IaTab.tsx` (detectado durante la inspección visual del Paso 0).
  - En Fase 8 hacer **solo "Pulido y cierre"** (nada de PPI).
- **PASO 4 (sobre `v4/f08-cierre`)**:
  - Auditoría de Fase 4 de `A` sobre todas las pantallas nuevas.
  - Repaso ítem por ítem de checklists `A`, `B`, `C` y los 3 puntos de `"Qué tiene que quedar"`.
  - Compilar y commitear `software/web/` (`npm --prefix interfaz run build`).
  - Regenerar y revisar todas las capturas visuales finales.
  - Actualizar `07_manual_de_uso.md`, `ESTADO.md`, `NOVEDADES.md` (`4.0.0` sin publicar), `avance_v4.md` y redactar `instrucciones/planes/informe_final_v4.md` con cómo abrir la app (`scripts\abrir_desarrollo.ps1`).
  - Dejar todo en verde (`scripts\verificar.ps1` `13/13 OK`), **sin unir a `main`, sin `git push` y sin publicar versiones**.

---

## 4. Trampas y reglas clave a no olvidar al retomar

1. **Restricción CHECK de `eventos_trabajo`** (`migraciones.py` línea 105): solo permite `tipo IN ('paso','detalle','aviso','seccion_lista','fin')`. Por eso `ia_avance` va como evento transitorio SSE y el snapshot persistible de línea de tiempo se guarda en un evento `detalle` (`paso="linea_tiempo"`, `metricas={"snapshot_json": ...}`). No cambiar `migraciones.py` en E32.
2. **`ruff check`**: correr `uv run ruff check codigo` (o lo que corre `scripts\verificar.ps1`); `interfaz\e2e\servidor_prueba.py` ya tiene líneas >120 previas que no son parte de este WIP.
3. **Archivos protegidos / sin tocar**:
   - No tocar ni commitear `instrucciones/18_arquitectura_y_capas_v3.md` (creado a pedido del usuario antes de esta serie; confirmarlo en el informe final).
   - No commitear `test-results/`, `interfaz/tsconfig.tsbuildinfo`, cambios de `instrucciones/planes/capturas_e9/` ni `capturas_e10/`, y dejar `software/web/` sin cambios hasta PASO 4.
   - Nunca tocar `software/datos/`, `software/informes/` ni `%APPDATA%\Inversor\`. Nunca llamadas reales a IA ni a brokers. Sin dependencias nuevas.

---

## 5. Prompt sugerido para retomar mañana

```text
Retomá la ejecución autónoma desde D:\trading en la rama actual v3/e32-progreso-ia.
Leé primero instrucciones/planes/retomar_v4.md, instrucciones/planes/avance_v4.md, AGENTS.md,
instrucciones/17_estimacion_tiempo_y_progreso_ia.md (C),
instrucciones/18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md (A) e
instrucciones/19_v4_estado_del_arte/SPEC_V4_ESTADO_DEL_ARTE.md (B).

Completá en una sola corrida sin frenar:
1. Terminar E32 en v3/e32-progreso-ia (backend + OpenAPI/esquema.d.ts + frontend LineaTiempoIA + pruebas + verificar.ps1 en 0 + informe E32 + commit).
2. Ejecutar PASO 3 (V4 Fases 1 a 8 de B en ramas encadenadas v4/f01-... a v4/f08-cierre; Fase 8 solo Pulido y cierre, nada de PPI; verificando scripts\verificar.ps1 en 0 y capturas en cada fase).
3. Ejecutar PASO 4 (cierre: Fase 4 de A, checklists A/B/C, compilar y commitear software/web, manual, ESTADO.md, NOVEDADES.md sin publicar, capturas finales e informe_final_v4.md con scripts\abrir_desarrollo.ps1).

No unas nada a main, no hagas git push ni publiques versiones.
```
