# Avance de construcción — Inversor 3 (Modo autónomo)

- **Commit base en `main`:** `7258ddb`
- **Respaldo inicial de datos/informes:** `D:\respaldo_inversor_20261208-1836`
- **Orden configurado:** `E0, E1, E2, E3, E4, E5, E5b, E6, E7a, E7b, E8a, E8b, E9, E10, E11, E12, E14` (`E13` excluida)

## Estado actual
- **Etapa en curso:** `Ninguna (Inversor 3.0.0 completado)`
- **Última etapa completada:** `E14` · Versión `3.0.0` (`E13` excluida)
- **Pendientes para la persona:**
  - (E0/E2) Probar manualmente doble clic en el ícono **Inversor** del escritorio y confirmar en "Actualizar informe" que Claude figura listo si tenés sesión `ant` o clave cargada.
  - (E3) Al abrir la app con tus archivos reales (`perfil_usuario.json` / `planes_usuario.json`), validar si tienen alguna clave mal escrita o sección nueva (`bonos`, `pesos`, `backtest`, `proyecciones`): ahora se reportan explícitamente con archivo y campo.
  - (E4) Opcional: correr `uv run pytest -m red` o una descarga real con `$env:INVERSOR_DATOS = "$env:TEMP\inversor-e4"` para confirmar las 6 fuentes externas en vivo.
  - (E5) Correr `uv run inversor calibrar` con tus datos reales y pegar el resultado en `ESTADO.md`. Cuando operes o mires la pantalla de un broker, cargar TIR y paridad de AL30, GD30 y GD35 en `codigo/tests/unidad/renta_fija/referencias_broker.json` para activar la verificación externa (`05` §2).
  - (E5b) Revisar y confirmar en `codigo/config/comisiones.json` (o en tus comisiones propias) las alícuotas vigentes de derechos BYMA y de tus brokers elegidos (`balanz`, `cocos`, `iol`, `bull`, `ppi`, `ieb`), y definir tus brokers en `perfil_usuario.json` (o desde la pantalla en E10).
  - (E6) Opcional en modo desarrollo: recorrido manual de la interfaz actual sobre FastAPI para inspeccionar visualmente el panel "Ver actividad" en vivo.
  - (E7a) Revisión visual manual de `11` §10.1 (ícono en barra de tareas/Alt+Tab sin agrupar con Python/Edge, DWM tema oscuro, enlace externo en navegador, exportar CSV y "Abrir carpeta").
  - (E7b) Escanear `dist\Inversor` / el instalador final manualmente con **Bitdefender Antivirus** (`WinDefend` está detenido por su presencia). Al finalizar E14 (`3.0.0`), completar bienvenida/importación desde el instalador real y revisar `11` §10.1 ("Desde E7b").
  - (E8a) En la app real, cargar tus claves de IA en el Administrador de credenciales (o migrar `ia.bin` previa desde la interfaz) y verificar una prueba de conexión en vivo contra tu proveedor elegido y/o servidor Ollama local. Los precios/límites pagos sin fuente verificada en `codigo/config/ia.json` quedan en `null` hasta confirmar catálogo vigente.
  - (E8b) Una vez configurada una clave real, probar generar un informe y mirar en Actividad el avance por sección contra los presupuestos de `14` §5.5; si querés medir una configuración más barata con llamadas reales, correr `uv run inversor evaluar-ia` confirmando con `SI`.
  - (E9) Revisión visual opcional de las capturas generadas en `instrucciones/planes/capturas_e9/` (`muestrario_claro.png`, `muestrario_oscuro.png`).
  - (E10) Usar la app completa con tus datos reales durante una corrida mensual para validar visualmente "Este mes", `Informe del mes`, `Actividad`, `Costos y brokers`, planes y perfil; capturas E10 en `instrucciones/planes/capturas_e10/`.
  - (E11) Revisión manual con **Narrador** de Windows, zoom `200%` en WebView2 y modo de **Alto contraste** sobre `Este mes` y el progreso en vivo (`iconos-revision.png` y capturas de regresión visual ya validadas en Edge sin cabeza).
  - (E12) Probar la importación en 3 pasos con un CSV real exportado desde tu broker para verificar el mapeo de columnas específico de ese broker.
  - (E14) Escaneo opcional con Bitdefender Antivirus sobre `publicaciones\Inversor-estable-Setup.exe` (`3.0.0`) y completar la bienvenida/importación cuando abras Inversor por primera vez.

**Publicación final:** `Inversor 3.0.0` publicado en `publicaciones\Inversor-estable-Setup.exe` (`93.26 MB`, `scripts\publicar.ps1` en verde) e instalado en `%LOCALAPPDATA%\Inversor\current\Inversor.exe` (`--silent`, `ExitCode = 0`). Resumen completo en [`informe_final_v3.md`](informe_final_v3.md).
- **Parche `3.0.1` (09/12/2026):** corrige la pantalla negra al iniciar "Generar informe" moviendo `TarjetaProgreso` dentro de `RouterProvider` (`__raiz.tsx`), encadena SSE hacia el trabajo hijo `analisis_trabajo_id`, corrige `modo === "solo_ia"`, agrega `LimiteErrores` y regresión E2E (`recorrido 13b`). Publicado e instalado en `%LOCALAPPDATA%\Inversor`.
- **Parche `3.0.2` (09/12/2026):** corrige `500 Error interno` al serializar corridas vacías (`{}`), fechas legadas (`DD/MM/YYYY`), listas nulas o `NaN`/`Inf` (`test_informes_tolerancia.py`), suma capa/pantalla `Registros` con redacción (`GET /api/v1/sistema/registros`, `test_registros_api.py`) y cambia toda la interfaz de terminología mensual a flujo a demanda (`Resumen actual`, `Informe completo`, `Generar informe a demanda`). Publicado e instalado en `%LOCALAPPDATA%\Inversor`.
- **Parche `3.0.3` (09/12/2026):** evita falsos errores en todas las pantallas sin informe/planes tratando `404 no_encontrado`/`sin_informe` como estado vacío en `useUltimoInforme()`, `EsteMes.tsx` y `Planes.tsx`; maneja `ErrorConfiguracion` como HTTP `422` en `errores.py`; tolera JSON/BOM inválido en `comisiones_repo.migrar_desde_perfil`, fechas legadas en `listar_informes`/`analisis.py` y ausencia de `huella` en `planes/paquete`. Publicado e instalado en `%LOCALAPPDATA%\Inversor`.
- **Parche `3.0.4` (09/12/2026):** corrige ejecución real de IA con Gemini (separa `GoogleSearch` de `response_mime_type="application/json"`, restringe `ThinkingConfig` a `gemini-3`/`4`, ajusta automáticamente el `modelo_principal` y recupera `404` de modelo inexistente en `PasarelaUnificada`, suma logs en `inversor.ia` y detalle real en `ErrorIA`, pobla modelos en `IaTab.tsx`) y reemplaza el spinner infinito de `Pasos.tsx` por estado `"actual"` en `AsistenteImportarCsv.tsx` y `Bienvenida.tsx` (`test_gemini_y_recuperacion.py`). Publicado e instalado en `%LOCALAPPDATA%\Inversor`.
- **Parche `3.0.5` (09/12/2026):** carga precios oficiales de Google AI en `codigo/config/ia.json` para modelos Gemini en `paid_tier` (`gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`, `gemini-flash-latest`, `gemini-pro-latest`), prioriza `gemini-2.5-flash` en `listar_modelos()` con límite `[:30]`, loguea `motivos_descarte` en `PasarelaUnificada`, prioriza el proveedor pedido en `crear_pasarela_ia` y propaga el modelo efectivo a `Sesion`. Publicado e instalado en `%LOCALAPPDATA%\Inversor`.
- **Parche `3.0.6` (09/12/2026):** `IaTab.tsx` consulta `GET /api/v1/ia/proveedores/{proveedor}/modelos` al abrir Configuración para poblar el selector con todos los modelos (`gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`, etc.), y `listar_modelos_proveedor` combina modelos en vivo + catálogo con respaldo offline. Publicado e instalado en `%LOCALAPPDATA%\Inversor`.
- **Parche `3.0.7` (09/12/2026):** corrige `TypeError: exceptions must derive from BaseException` envolviendo `ErrorLLM` en `ExcepcionLLM(Exception)` en los 5 adaptadores y usando `esfuerzo="bajo"` + `max_tokens_salida=256` en `probar(generar=True)`; agrega orden dinámico por versión (`modelos_orden.py`), sincronización y persistencia automática en `ia_usuario.json` desde `/modelos`, `probar()` y errores de modelo deprecado, precios citados de Gemini en `codigo/config/ia.json`, botón **Actualizar modelos**, logging de errores HTTP/IA e interfaz vía `POST /api/v1/sistema/registros/cliente` y orden cronológico en `leer_registros_recientes()`. Publicado e instalado en `%LOCALAPPDATA%\Inversor`.
- **Parche `3.0.8` (09/12/2026):** eleva `max_output_tokens` en `AdaptadorGemini` (`16384`/`24576`) y acota `thinking_level` (`LOW`/`MEDIUM`) para que los tokens de pensamiento de `gemini-2.5`/`3.x`/`4` no corten las respuestas por `MAX_TOKENS`, duplica `max_tokens_salida` en `PasarelaUnificada` al reintentar tras corte por largo, registra el desglose de pensamiento en `inversor.ia` e incluye motivo real (`nivel="error"`) y enlace **Ver registros técnicos** en **Actividad**. Publicado e instalado en `%LOCALAPPDATA%\Inversor`.

## Registro de etapas
| Etapa | Rama | Commit final | Pruebas | Estado |
|---|---|---|---|---|
| E0 | `v3/e00-preparacion` | `8603e4f` | `220` pytest + `7/7` JS + humo `3.14.6` (`ok`) + `pip-audit` (`0` hallazgos) | Hecha |
| E1 | `v3/e01-golden` | `7a01bde` | `230` pytest (`8/8` golden en `9.1s`, `2/2` guardia) + `7/7` JS | Hecha |
| E2 | `v3/e02-capas` | `dfc442f` | `235` pytest (`5/5` arquitectura, `8/8` golden 0 diffs) + `lint-imports` (`5/5`) + `7/7` JS | Hecha |
| E3 | `v3/e03-nucleo-config` | `1cc8279` | `253` pytest (`9` nucleo, `7` config, `2` CLI código 2, `8/8` golden 0 diffs) + `mypy --strict` (`13/13`) + `7/7` JS | Hecha |
| E4 | `v3/e04-fuentes` | `e330e7e` | `302` pytest (`47` contratos `7×6`, migración 4, `2` rezagos/calidad, `8/8` golden 0 diffs) + `mypy` (`13/13`) + `7/7` JS | Hecha |
| E5 | `v3/e05-motor` | `6506efe` | `317` pytest (`8` propiedades `500` ej., `2` rendimiento `<=300ms`/`<=50ms`, `1` skip broker, `8/8` golden autorizado) + `7/7` JS | Hecha |
| E5b | `v3/e05b-brokers-costos` | `ca45984` | `329` pytest (`6` prop. costos `500` ej., `4` ejemplos/catálogo, `1` minimización IA, `8/8` golden 0 diffs) + `inversor costos` + `7/7` JS | Hecha |
| E6 | `v3/e06-api-fastapi` | `9547cc4` | `374` pytest (`45` seguridad + API, `8/8` golden autorizado, migraciones 6-7, trabajos/SSE) + OpenAPI OK + `lint-imports` `6/6` + `7/7` JS | Hecha |
| E7a | `v3/e07a-escritorio-ventana` | `f7de34f` | `31/31` escritorio (`arranque_ms <= 2500` real, mutex, reemplazo, modo seguro) + `363` pytest en `verificar.ps1` + OpenAPI OK + `7/7` JS | Hecha |
| E7b | `v3/e07b-empaquetado-velopack` | `b21df5c` | `empaquetar.ps1` (`1.372 s`) + `probar_actualizacion.ps1` (`8/8` pasos, delta `0.57 MB`, esquema futuro) + `372` pytest en `verificar.ps1` + OpenAPI OK + `7/7` JS | Hecha |
| E8a | `v3/e08a-pasarela-ia` | `dd37b1d` | `61` pasarela+seguridad+API §5 + `387` pytest en `verificar.ps1` (`8/8` golden 0 diffs) + `16/16` `mypy` + `6/6` `lint-imports` + OpenAPI OK + `pip-audit` `0` + `7/7` JS | Hecha |
| E8b | `v3/e08b-ia-grafo` | `790c050` | `5/5` `ia_grafo` + `evaluar-ia --simulada` (`10/10`, `adoptar=SI`) + `392` pytest en `verificar.ps1` (`8/8` golden autorizado en `08`) + `OpenAPI OK` + `6/6` `lint-imports` | Hecha |
| E9 | `v3/e09-interfaz-base` | `e5befec` | `18/18` Vitest + `build` `193.66 KB` gzip + `a11y` 0 violaciones WCAG 2.2 AA / CSP + `npm audit 0` + `392` pytest | Hecha |
| E10 | `v3/e10-interfaz-pantallas` | `cd86939` | `22/22` Vitest + `build` `200.12 KB` gzip en `software/web/` + `3/3` Playwright (`a11y`+`e2e` 1–11 y 14–17) + `391` pytest (`8/8` golden) + sin `motor.js` ni `innerHTML` | Hecha |
| E11 | `v3/e11-pulido-visual` | `b8615ca` | `validar_paleta.py` (`11.78`/`10.15`) + `scripts/iconos.py` (`4/4` tests) + CSP Trusted Types + `4/4` Playwright (`visual` `20` capturas) + `391` pytest + `22/22` Vitest | Hecha |
| E12 | `v3/e12-cartera-real` | `ccdc325` | `397` pytest (`test_privacidad_tenencias`, `test_cartera_e12`, `8/8` golden intacto) + `test_aporte.py --hypothesis-profile=completo` (`2/2`) + `5/5` Playwright (`tenencias` + `visual`) + `22/22` Vitest | Hecha |
| E13 | `—` | `—` | Excluida explícitamente del alcance por decisión en `modo_autonomo.md` | Excluida |
| E14 | `v3/e14-cierre` | `fb6ede7` | Versión `3.0.0`, manual v3, `14_como_quedo_v3.md`, `verificar.ps1` (`397` pytest + `5/5` Playwright), `probar_actualizacion.ps1` (`8/8`) y publicación `3.0.0` | Hecha |

## Ampliación «Observatorio económico» (E24–E30)

- **Estado:** `E30 cerrada y unida a main` — ampliación «Observatorio económico» completa (`E24`–`E30`).
- **Pendientes para la persona (Observatorio):**
  - (E24) Revisar términos de `ambito`, `iprofesional` y `cnbc` (feeds RSS HTTP `200` dejados `activa: false` por `DO-07`).
  - **(post-E30, 10/12/2026) Resuelto:** se investigaron de nuevo `bcra_prensa`, `indec_informes`, `mecon_finanzas`, `boletin_oficial`, `cnv`, `byma` y `fmi` (pedido directo de la persona) y se sacaron del catálogo: ninguna tiene hoy un RSS oficial verificable (siguen en `403`/`404`/HTML, y el único candidato para `fmi`, `mediacenter.imf.org/rss`, es un agregador de video de un tercero —`thenewsmarket.com`— y no comunicados oficiales de `imf.org`). Catálogo: `22` → `15` fuentes. Se agrega también progreso en vivo de "Actualizar noticias" (antes solo mostraba un aviso fijo). Detalle en `decisiones_autonomas.md`; muestrario con capturas en [`2026-12-10-observatorio-muestrario.md`](2026-12-10-observatorio-muestrario.md).
  - **(post-E30, 10/12/2026) Aviso legal dentro de la app:** la persona va a subir el repositorio como público, así que se copió el borrador de aviso legal a `AVISO_LEGAL.md` (raíz, antes de lo previsto para `E23`) y se agregó un gate bloqueante (`AvisoLegalGate`) que exige marcar "Leí y entendí este aviso" y tocar "Leí y acepto" antes de ver cualquier pantalla, con la aceptación guardada como preferencia versionada (`aviso_legal_version`). Detalle completo en `decisiones_autonomas.md`.
  - (E24) Opcional: correr `uv run inversor noticias actualizar` en vivo para verificar las 7 fuentes oficiales activas (`bcra_comunicaciones_a`, `fed_prensa`, `bls`, `bea`, `eia`, `bce`, `bcb_brasil`).
  - (E25) Inspeccionar el dossier armado (`uv run inversor noticias dossier`) tras una corrida con noticias reales; opcionalmente agregar fechas verificadas (FOMC/INDEC/BCRA) en `codigo/config/agenda.json`.
  - (E26) Opcional al conectar IA real: revisar la calidad de hechos y citas textuales extraídas por `lector_noticias` sobre documentos reales.

| Etapa | Rama | Estado | Resumen verificaciones |
|---|---|---|---|
| E24 | `v3/e24-fuentes-noticias` | Hecha | Migración `12` (`M-O1`), `xml_seguro` + `solicitar_bytes`, 7 fuentes oficiales verificadas y activadas, CLI `inversor noticias`, trabajo `ingesta_noticias`, guardia ampliada, `scripts\verificar.ps1` y filtro de etapa en verde (`96c6ea3`) |
| E25 | `v3/e25-base-conocimiento` | Hecha | Agenda + pagos `bonos.json`, `historias`/`intensidad`/`dossier` deterministas con Hypothesis completo, Migración `13` (`dossiers`), CLI `dossier`, grupo golden `09_observatorio.json` (2x `pytest -m golden` `9/9`, `01..08` intactos) y `scripts\verificar.ps1` en verde (`7aa4b25`) |
| E26 | `v3/e26-lectores-ia` | Hecha | `TipoTarea.LECTOR_NOTICIAS`, `citas.py` textual + cifras citadas, `completar()` con `[[...]]`, Migración `14` (`hechos` + reuso sin re-llamada), `reparar_salida` 1x, `evaluar-ia --simulada` (`10/10` + `lector_observatorio OK`) y `scripts\verificar.ps1` en verde (golden intacto) (`f14c597`) |
| E27 | `v3/e27-pensador-critico-grafo` | Hecha | Pensador, crítico, tesis (`migración 15`) y grafo integrado; `568` pytest (`8/8` golden, solo `08` con diff autorizado) + `verificar.ps1` completo en verde (`12/12`, `359.78s`) + `6/6` Playwright (`839db28`) |
| E28 | `v3/e28-seguimiento-senales` | Hecha | Seguimiento de señales sin IA y sin mirar el futuro (`migración 16`), tablero de aciertos, gancho en la corrida mensual, CLI `noticias seguimiento` y marcas `{{seg.*.cambio}}` para el pensador; `589` pytest (golden sin cambios) + `verificar.ps1` completo en verde (`12/12`, `367.31s`) — detalle en [`2026-12-10-v3-e28-seguimiento-senales.md`](2026-12-10-v3-e28-seguimiento-senales.md) |
| E29 | `v3/e29-api-e-interfaz` | Hecha | API `/api/v1/observatorio/*` (12 rutas, S-38) y pantalla `Observatorio.tsx` (6 pestañas); `622` pytest (golden intacto) + `verificar.ps1` completo en verde (`12/12`, `383.14s`) + `9/9` Playwright (a11y, e2e recorrido 18, 8 instantáneas nuevas) + `26/26` Vitest — detalle en [`2026-12-10-v3-e29-api-e-interfaz.md`](2026-12-10-v3-e29-api-e-interfaz.md) |
| E30 | `v3/e30-modelo-local-y-cierre` | Hecha | Modelo local 16k y corte de contexto, 6 casos de evaluación del Observatorio, medición de tiempos con IA simulada, documentación y cierre final; `627` pytest (golden intacto) + `verificar.ps1` completo en verde (`12/12`, `420.67s`) + `evaluar-ia --simulada` (`10/10` + `6/6` Observatorio) — detalle en [`2026-12-10-v3-e30-modelo-local-y-cierre.md`](2026-12-10-v3-e30-modelo-local-y-cierre.md) |

### Cierre de E27 y E28

E27 quedó cerrada y unida a `main` con `git merge --ff-only`. Detalle completo en
[`2026-12-09-v3-e27-pensador-critico-grafo.md`](2026-12-09-v3-e27-pensador-critico-grafo.md).
Resumen: migración `15` (`tesis`), dominio de validación, pensador/crítico con orquestación
completa, grafo integrado en `analisis_ia.py` (sección `vision` siempre presente, estratega con
evidencia obligatoria y `contradice_tesis` informativo, revisor con escenario adverso), API
conectada de punta a punta vía `repo_obs=observatorio_repo`. El bloqueo que detuvo la etapa (el
clasificador de modo automático de la sesión denegó `--actualizar-golden` con "Undermining
Oversight") se resolvió con autorización explícita de la persona ("Seguí y cerrá E27"); el diff
de golden resultante fue exactamente el previsto (6 campos, solo en `08_corrida_ia_simulada.json`).

E28 quedó cerrada y unida a `main` con `git merge --ff-only`, sin ningún bloqueo. Detalle completo
en [`2026-12-10-v3-e28-seguimiento-senales.md`](2026-12-10-v3-e28-seguimiento-senales.md). Resumen:
`dominio/observatorio/seguimiento.py` (puro, sin mirar el futuro vía `disponible_en()` y ventanas
de σ anteriores a `fecha_tesis`), migración `16` (`senales`, `evaluaciones_senal`) con copia
idempotente desde `tesis.contenido_json`, `evaluar_senales_vencidas()` en `aplicacion/observatorio.py`,
gancho `evaluar_seguimiento_fn` en la corrida mensual (antes del análisis con IA), CLI
`inversor noticias seguimiento` y marcas `{{seg.<codigo>.cambio}}` para el pensador. Código de
backend/CLI puro: sin cambios de golden, de OpenAPI ni de capturas visuales.

### Cierre de E29

E29 quedó cerrada y unida a `main` con `git merge --ff-only`, sin ningún bloqueo. Detalle completo en
[`2026-12-10-v3-e29-api-e-interfaz.md`](2026-12-10-v3-e29-api-e-interfaz.md). Resumen: API REST completa
bajo `/api/v1/observatorio/*` (estado, historias, documento, tesis + historial, señales, aciertos,
agenda, fuentes con alta/baja y validación S-38), pantalla `Observatorio.tsx` con sus 6 pestañas
(Hoy, Visión de la IA, Escenarios y señales, Agenda, Historial, Fuentes), nota de hecho con cita y
enlace externo seguro, grupo de navegación nuevo. Cobertura de pruebas: Vitest+MSW (3 casos),
Playwright a11y (WCAG 2.2 AA claro/oscuro), e2e (recorrido 18: historias → nota de hecho → enlace
afuera → fuente propia inválida) y visual (4 pestañas × 2 tamaños). Las 9 integraciones de `04 §6.3`
en pantallas existentes (EsteMes, ArgentinaMundo, Bonos/Acciones/Fondos, Planes/Proyecciones,
InformeMes, Historial, Actividad, PanelGenerarInforme, Sistema→IA) quedan pendientes y documentadas:
varias requieren una capacidad de consulta nueva en el backend que esta etapa no improvisó.

- **Migraciones ya aplicadas:** `12` (E24), `13` (E25), `14` (E26), `15` (`tesis` — E27), `16`
  (`senales`/`evaluaciones_senal` — E28). E29 y E30 no agregaron migraciones.
- **Etapas:** ninguna restante. Ampliación «Observatorio económico» (`E24`–`E30`) completa; cierre
  final en [`informe_final_observatorio.md`](informe_final_observatorio.md).
- **Pendiente para después de E30 (fuera del modo autónomo salvo indicación en contrario):** las 9
  integraciones de `04 §6.3` en pantallas existentes (ver «Cierre de E29» arriba), agregar las fuentes
  locales `.woff2` (`InterVariable.woff2` y `JetBrainsMono-Variable.woff2` + `OFL.txt`) en
  `interfaz/public/fuentes/` (no descargadas por política sin red en build; la interfaz usa pilas de sistema
  mientras tanto) y los pendientes humanos listados en `informe_final_observatorio.md` (Ollama real,
  medición de latencia real, E13).

### Cierre de E30

E30 quedó cerrada y unida a `main` con `git merge --ff-only`. Detalle completo en
[`2026-12-10-v3-e30-modelo-local-y-cierre.md`](2026-12-10-v3-e30-modelo-local-y-cierre.md). Resumen:
aviso fijo de `OLLAMA_CONTEXT_LENGTH` en `Sistema → IA → Local`, dos pruebas de modelo local (perfil
compacto de 16k completa sin errores de contexto; un corte de contexto agrega el aviso), 6 casos de
evaluación del Observatorio (inyección, cifras, rumor, contradictorio entre fuentes, vacío, largo)
sumados a `inversor evaluar-ia --simulada`, medición de tiempos del pipeline con IA simulada
(despreciable frente a los presupuestos de `15/03`§8 — la latencia real del proveedor queda como
pendiente humano), sección nueva "7. Observatorio económico" en el manual de uso y cierre de toda la
ampliación en `informe_final_observatorio.md`.
