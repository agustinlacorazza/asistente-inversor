# Avance de ejecución — Rediseño E31, Línea de Tiempo E32 e Inversor v4

- **Rama actual:** `v4/f08-cierre` (encadenada desde `v4/f07-renta-fija`; `main` intacta en `77aca27`)
- **Guía de continuación:** `instrucciones/planes/retomar_v4.md`
- **Documentos rectores:**
  - `AGENTS.md`
  - `instrucciones/18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md` (**A**)
  - `instrucciones/19_v4_estado_del_arte/SPEC_V4_ESTADO_DEL_ARTE.md` (**B**)
  - `instrucciones/17_estimacion_tiempo_y_progreso_ia.md` (**C**)

## Estado por etapa

| Bloque / Fase | Rama | Estado | Resumen |
|---|---|---|---|
| **E31 Fase 0** | `v3/e31-rediseno-interfaz` | Hecha (`406e51a`) | Plan E31 + línea base Vitest (`37/37`) y Playwright (`9/9`). |
| **E31 Fase 1** | `v3/e31-rediseno-interfaz` | Hecha (`b96beba`) | Tokens, `base.css`, `ADR-002`, navegación 4 grupos, `EncabezadoPagina`, `__raiz.tsx`. |
| **E31 Paso 0** | `v3/e31-rediseno-interfaz` | Hecha | Limpieza git/test-results, `--sombra-1: none`, foco `forced-colors`, atajo `N` abre `PanelGenerarInforme`, colapso único, versión sin hardcodear, textos en `TEXTOS`, 30 snapshots actualizados y revisados, `scripts\verificar.ps1` `12/12 OK`. |
| **E31 Paso 1 (A Fase 2)** | `v3/e31-rediseno-interfaz` | Hecha | Componentes core (`KpiCard`, `TablaFinanciera`, gráficos crosshair, `Boton`, formularios, capas flotantes, `Esqueleto`, `Muestrario`). `verificar.ps1` `12/12 OK` (`646` pytest, `44` Vitest, `9` Playwright). |
| **E32 (C completo)** | `v3/e32-progreso-ia` | Hecha | Estimación pre-corrida + línea de tiempo en vivo y en detalle de trabajo + timeout adaptativo local (`verificar.ps1` `12/12 OK`, `656` pytest, `47` Vitest, `9` Playwright). |
| **v4 Fase 1** | `v4/f01-fundaciones` | Hecha | 5 hubs, redirecciones Zod, oscuro por defecto, `IndicadorDatos`, `SelectorMoneda`, `etiquetas.ts`/`metricas.ts`, ESLint anti-`snake_case`, `Sin dato` en `Cifra`, `verificar.ps1` `12/12 OK` (`659` pytest, `49` Vitest, `9` Playwright). |
| **v4 Fase 2** | `v4/f02-evidencia` | Hecha | `evidencia.py`, `esquema_proponer` v2, `construir_detallado`, migración 17 (`propuestas_ia`/`consultas_ia`/`aprobaciones_decision`), `GET /api/v1/decidir/propuestas`, SSE `propuesta_lista`. `verificar.ps1` `12/12 OK` (`666` pytest, `evaluar-ia` 10/10 + 6/6, golden intacto). |
| **v4 Fase 3** | `v4/f03-motor` | Hecha | `compras_con_costos.py`, `interfaz/src/motor/*` (`Dec` BigInt + 3.000 vectores 6/6 paridad + `p95 < 50 ms`), `contexto_decision.py` + `GET /api/v1/decidir/contexto`, contrato `import-linter` #7, paso 13 en `verificar.ps1` (`13/13 OK`, `673` pytest, `56` Vitest, `9` Playwright). |
| **v4 Fase 4** | `v4/f04-decidir` | Hecha | `DecidirHoy.tsx` (3 pasos + `LineaTiempoIA`), `TarjetaPropuesta`, `BarraLimites`, `FilaKpiDecision`, `PanelEvidencia`, `POST /api/v1/decidir/aprobaciones` (autoridad Python), `recorrido 19` offline y cero claves internas/s-d en los 5 hubs. `verificar.ps1` `13/13 OK` (`676` pytest, `61` Vitest, `10` Playwright). |
| **v4 Fase 5** | `v4/f05-consultas` | Hecha | `consulta_ia.py` + saneamiento 27 casos, privacidad sin montos, Migración 18 (`consulta_ia` en `trabajos`), `PreguntaleIA.tsx`, `PresupuestoIA.tsx`, `GET /api/v1/ia/calidad`, 8 capturas revisadas. `verificar.ps1` `13/13 OK` (`706` pytest, `64` Vitest, `10` Playwright). |
| **v4 Fase 6** | `v4/f06-cartera` | Hecha | `dominio/ordenes/limites.py`, migración 19 (`lotes_orden`, `ordenes_v4`, `eventos_orden`), `aplicacion/ordenes.py` (`ppi_* -> 403`), `Ordenes.tsx`/`LoteOrdenes.tsx`, `Pasar a órdenes` en `DecidirHoy.tsx`, `limites_ordenes` en `PerfilTab.tsx`, `"Sin dato"` en costos. `verificar.ps1` `13/13 OK` (`711` pytest, `66` Vitest, `10` Playwright). |
| **v4 Fase 7** | `v4/f07-renta-fija` | Hecha | Migraciones 20–21, `indexados.py`/`duales.py`/`dollar_linked.py`, `/api/v1/mercado/{instrumentos,flujos,verificaciones}`, `carry_pesos`+`valor_bonos` (parámetros commiteados antes del backtest)+`reparto_igual`, `seguimiento.py`+`/api/v1/seguimiento`, `Pesos.tsx`+`Seguimiento.tsx`+`Estrategias.tsx`. `verificar.ps1` `13/13 OK` (`732` pytest, `68` Vitest, `10` Playwright). |
| **v4 Fase 8 + Cierre** | `v4/f08-cierre` | Hecha | Solo "Pulido y cierre" (sin PPI), `EsteMes.tsx` eliminada, barrido §6 / Diseño Fase 4, 30 capturas visuales inspeccionadas, `software/web` compilada, manual + `ESTADO.md` + `NOVEDADES.md` (`4.0.0` sin publicar), [`informe_final_v4.md`](informe_final_v4.md) y `scripts\verificar.ps1` `13/13 OK`. |

## Pendientes humanos conocidos
- Agregar manualmente `InterVariable.woff2`, `JetBrainsMono-Variable.woff2` y sus licencias `OFL.txt` en `interfaz/public/fuentes/` (`ADR-002`).
- `instrucciones/18_arquitectura_y_capas_v3.md` fue creado previamente a pedido del usuario; queda sin tocar fuera del flujo de ramas v4.
