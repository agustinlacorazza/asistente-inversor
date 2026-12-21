# Estado

## 08/12/2026 · versión 0.1.0

Hecho:
- Datos, analítica, backtest, cartera con límites, proyecciones, informe, panel web y lanzadores.
- Agentes de IA implementados y probados con un cliente simulado.
- 22 pruebas automáticas.
- Corrida completa con datos reales (sin IA) y revisión del panel en navegador (escritorio, celular,
  claro y oscuro).

Sin probar todavía:
- Una corrida real con IA (tiene costo y requiere credencial).
- Cauciones con el mercado abierto (el 08/12 fue feriado).
- TIR de los bonos contra la que muestra un broker.

Pendientes: ver `instrucciones/08_como_quedo_construido.md`.

## Próximo: versión 2

Plan escrito en `instrucciones/09_v2_plan_y_prompts.md` (con los documentos 10 y 11).

**Etapa 9 (base): hecha** y unida a `main`, con el plan en
`instrucciones/planes/2026-12-08-etapa-9-base.md`. 58 pruebas pasan; panel revisado en navegador sobre una
copia de los datos (claro, oscuro, celular) y migración verificada en esa copia.

Los archivos del prototipo que estaban en la raíz se movieron, sin abrirlos, a `software/datos/legado/`
(fuera de git).

Detalles menores anotados en la revisión:
- La validación del perfil no revisa las secciones `bonos`, `pesos`, `backtest` ni `proyecciones`.
- Con un perfil inválido, la línea de comandos muestra el error como traza de Python.
- Si una copia de la base falla a mitad, puede quedar un archivo `.tmp` en `copias/`.

**Etapa 10 (aplicación de escritorio): hecha** y unida a `main`, con el plan en
`instrucciones/planes/2026-12-08-etapa-10-escritorio.md`. 99 pruebas pasan. Probado con la aplicación real
sobre una copia de los datos: ventana propia sin barra de direcciones, segundo arranque sin segundo
servidor, apagado 7 s después de cerrar, cierre a mitad de un informe (lo termina y se apaga) y cuadro de
error con una base dañada. Falta usarla sobre tus datos reales: en el primer arranque se migra la base
(deja antes una copia).

**Corregido (anterior a la etapa 10):** la fuente pone el volumen de los bonos en 0 al empezar cada día, así
que en feriados, fines de semana y antes de la apertura se descartaban todos y su parte pasaba a liquidez sin
aviso. Ahora, si ningún bono registra operaciones, se usan los del último cierre y el informe avisa que no se
pudo comprobar la liquidez. Si ningún bono cumple las reglas, queda dicho en "Límites que actuaron".

Detalles menores de la etapa 10:
- ~~Un panel abierto con una versión anterior no se detecta.~~ Corregido el 08/12/2026: el icono lo cierra
  y abre la versión nueva (probado entre procesos reales; 204 pruebas pasan).
- Abrir la ventana anclada desde la barra de tareas la agrupa como Edge.

Siguiente: etapa 11 (pantalla de carga del informe).

**Planes a 3 y 6 meses (doc 12, etapas P1 a P9): hechas** y unidas a `main`, con el plan en
`instrucciones/planes/2026-12-08-planes-3-y-6-meses.md`. 179 pruebas pasan. Panel revisado en navegador sobre una copia de los datos (claro, oscuro,
celular, monto chico, normal y enorme). Planes y paquete se arman en 1,4 s; la prueba histórica tarda
cerca de 1 minuto y se repite cada 3 meses.

**Qué dio la prueba histórica** (datos reales al 08/12/2026, configuración actual):

| Plan | Decisiones (indep.) | Pérdidas mayores a lo previsto | Dentro del rango (ideal 80%) | Le ganó a la referencia | Medio / referencia | Peor caída / referencia |
|---|---|---:|---:|---:|---|---|
| Moderado 3 m | 84 (28) | 1 | 52% | 38% | 0,6% / 1,7% | −16,2% / −13,8% |
| Alto 3 m | 84 (28) | 2 | 49% | 43% | 2,4% / 2,7% | −23,7% / −26,9% |
| Moderado 6 m | 81 (14) | 1 | 51% | 48% | 3,8% / 4,1% | −17,8% / −10,6% |
| Alto 6 m | 81 (14) | 1 | 54% | 53% | 8,0% / 6,9% | −22,9% / −21,4% |

El control de riesgo aguantó, pero **no hay ventaja demostrada** sobre la referencia y el rango probable
quedó angosto (se escapó más por arriba que por abajo). Las reglas de tendencia y de sectores no aprobaron,
así que no inclinan los planes. No se ajustaron parámetros para que apruebe.

**Decidido el 08/12/2026:** los planes quedan **sin prima de las acciones** y sin los costos propuestos
(`null` en `codigo/config/planes.json`). Las acciones se toman rindiendo la tasa del Tesoro y se descuenta
el costo del perfil; por eso pesan menos y quedan más dólares sin invertir.

Sin probar todavía: la explicación de los planes con IA real, y el cierre de un plan con datos reales (el
primero vence a los 3 meses).

**IA a elección (Claude, OpenAI o Gemini): hecha** y unida a `main`, con el plan en
`instrucciones/planes/2026-12-08-ia-openai-gemini.md`. 195 pruebas pasan. El panel se revisó con Gemini simulado. **No se hizo ninguna llamada real**: falta una
primera corrida con tu clave para confirmar que la API la acepta y ver cuánto cuesta.

**Carga y prueba de claves de IA en el panel (DPAPI + 2 preguntas de recuperación): hecha** y unida a `main`, con diseño en `instrucciones/planes/2026-12-08-claves-ia-panel-diseno.md`. Permite pegar la API key en **Actualizar informe**, probar conexión sin gasto (`/models`, tilde verde), guardar cifrado con DPAPI de Windows + contraseña/PIN y recuperar acceso respondiendo 2 preguntas propias.

## Versión 3: protocolo escrito y ejecución autónoma (08/12/2026)

Protocolo técnico completo en `instrucciones/13_estado_del_arte/` con etapas `E0` a `E14` (con `E13` excluida en modo autónomo según `instrucciones/planes/modo_autonomo.md`).

- **E0 · Preparación, reglas y correcciones urgentes: hecha** y unida a `main`.
  - Entorno `uv 0.13.13` con Python `3.14.6` (`.python-version`, `pyproject.toml`, `uv.lock`) verificado con `scripts/humo_factibilidad.py` (`ventana: ok`, `keyring: ok`, `empaquetado: ok`).
  - `ADR-001` fija `httpx2` + `httpx2.MockTransport` como cliente HTTP único (`03_backend.md` actualizado).
  - Reglas unificadas en `AGENTS.md` (con sección `Modo autónomo`); `CLAUDE.md` y `GEMINI.md` apuntan a `@AGENTS.md`.
  - Correcciones con TDD: credenciales de Claude (`api_key`, `auth_token`, sesión `ant` sin argumentos) en `proveedores.py` + `app.js`, y uso del aporte del mes en la proyección a 10 años en `pipeline.py`.
  - Verificación unificada en `scripts/verificar.ps1`: `220` pruebas Python en `pytest` (con bloqueo de red y carpetas temporales en `conftest.py`), `ruff`, `pip-audit` y pruebas JS (`7/7`) en verde.
- **E1 · Pruebas de caracterización (golden master): hecha** y unida a `main`.
  - Generador determinista de base sintética a 15 años (`codigo/tests/datos_sinteticos/generar.py`, `0.85s`) con fecha congelada (`time-machine`).
  - Comparador recursivo con tolerancias `1e-9`/`1e-12` (`codigo/tests/golden/comparar.py`), guardia anti-datos-reales (`codigo/tests/test_guardia_datos.py`) e instantáneas de los **8 grupos** (`01_corrida_mensual` a `08_corrida_ia_simulada`, incluyendo IA simulada por `16` D-31) en `~9.1s`.
  - Cero cambios en `codigo/inversor/`; verificación completa en `230` pruebas Python + `7/7` JS.
- **E2 · Reestructuración en capas: hecha** y unida a `main`.
  - Separación estricta de `codigo/inversor/` en las 7 capas (`nucleo`, `config`, `dominio`, `aplicacion`, `adaptadores`, `api`, `escritorio`) + retiro completo de los 29 archivos planos anteriores.
  - Todo `dominio/` quedó puro (sin SQLite, HTTP, subprocesos ni `config.carga`), con todos sus archivos en ≤ 377 líneas y sin globales mutables (`fuentes.viejos` eliminado).
  - Contratos de `import-linter` activos en `pyproject.toml` (`5 kept, 0 broken`) + `codigo/tests/arquitectura/test_arquitectura.py` (`5/5`) + pruebas reorganizadas en `unidad/` e `integracion/`.
  - Golden master (`8/8`) con **0 diferencias** y verificación completa en verde (`235` pruebas Python + `7/7` JS + `pip-audit` `0` hallazgos).
- **E3 · Configuración tipada, núcleo y monedas: hecha** y unida a `main`.
  - `nucleo/` con tipado estricto (`mypy --strict`, `13` archivos fuente sin errores): `errores.py` (`ErrorInversor` y subclases), `procedencia.py` (`Procedencia`, `Dato[T]`), `dinero.py` (`Moneda`, `Cambio`, `Monto` en `Decimal`, `TipoDeCambio`, `cantidad_lotes` con `ROUND_DOWN`), `fechas.py` (`ZoneInfo("America/Argentina/Buenos_Aires")` + `tzdata` + `Reloj` inyectable + `dias_habiles`), `formato.py` (tabla compartida `formato_casos.json` es-AR y `s/d` en no finitos) y `huella.py` (`huella_json` + `huella_codigo`). Se eliminó `datetime.now()` de `aplicacion/corrida_mensual.py`.
  - `config/` con modelos Pydantic v2 (`extra="forbid"`, descarte recursivo de claves `_*`), `migraciones.py` (`version_config = 1`), validación cruzada (`validar_todo`), errores en español (`archivo → campo: motivo`), esquemas exportados en `codigo/config/esquemas/*.schema.json` y salida CLI con código `2` sin traza.
  - Verificación completa en verde: `mypy` (`13` archivos, `0` errores), `253` pruebas Python (incluido `8/8` golden con **0 diferencias**), `5/5` contratos `import-linter`, `pip-audit` (`0` hallazgos) y `7/7` pruebas JS.
- **E4 · Fuentes, caché fechada y calidad: hecha** y unida a `main`.
  - Cliente HTTP común `ClienteHttp` sobre `httpx2` (`ADR-001` en runtime): `User-Agent: Inversor/3 (uso personal)`, tope 20 MB, semáforos (8 total, 4 por host), reintentos en red/429/5xx respetando `Retry-After`, condicionales `If-None-Match` / `If-Modified-Since` (`304`) y respaldo en SQLite.
  - Migración 4 (`respuestas_fuente`, `salud_fuentes`, `feriados` `STRICT` + migración automática de `cache/*.json` sin borrar carpeta) y modelos Pydantic en las 6 fuentes (`bcra`, `argentinadatos`, `dolarapi`, `data912`, `byma`, `yahoo`) más descarga de feriados, eventos `N de M` y flag `--completo` en `actualizar`.
  - Rezagos de publicación (`dominio/mercado/rezagos.py` + `publicacion` en `universo.json`) y controles completos `evaluar_calidad` / `Hallazgo` (`04` §7).
  - Verificación completa en verde: `47` pruebas de contratos (`7` casos × `6` fuentes + caché/HTTP/migración 4), `8/8` golden con **0 diferencias**, `302` pruebas en `verificar.ps1`, `pip-audit` (`0` hallazgos) y `7/7` JS.
- **E5 · Motor numérico, calibración y criterio de reglas: hecha** y unida a `main`.
  - `numpy>=2.1` y `scipy>=1.14` en runtime: TIR con `scipy.optimize.brentq` (`0` diferencias en `05_renta_fija`), medidas de riesgo y simulación vectorizadas (`PCG64`, bootstrap estacionario Politis-Romano) cumpliendo presupuestos (`<= 300 ms` simulación, `<= 50 ms p95` `calcular()`) y equivalencia estadística (`<= 2%` en `p10`/`p50`/`p90`).
  - Compras en `Decimal` + `cantidad_lotes` (`ROUND_DOWN`), rezagos de publicación en `backtest`, criterio estadístico de 4 condiciones + ajuste de Holm + tabla `pruebas_reglas` (migración 5), calibración fuera de muestra (`calibracion.py` + `inversor calibrar --base-sintetica`) y 11 propiedades Hypothesis verificadas a 500 ejemplos (`--hypothesis-profile=completo`).
  - Golden master actualizado únicamente en las secciones autorizadas (`instrucciones/planes/diferencias_golden_e5.md`), con `86/86` paridad JS intacta, `317` pruebas en `verificar.ps1` (`0` fallos, `1` skip documentado en `referencias_broker.json`), `pip-audit` (`0` hallazgos) y `7/7` JS.
- **E5b · Brokers, comisiones y rentabilidad neta: hecha** y unida a `main`.
  - Catálogo trazable `codigo/config/comisiones.json` (`CatalogoComisiones` Pydantic, `iva_pct = 21` con fuente Ley 23.349 Art. 28; comisiones de brokers y derechos BYMA en `null` / `s/d` sin inventar valores hasta confirmación manual), esquemas exportados y sección `brokers` en `Perfil` (incluida `comisiones_propias` temporal hasta migración 6 en E6).
  - Paquete puro `dominio/costos/` (`DesgloseCosto`, `costo_operacion` en `Decimal`, `ida_y_vuelta`, `broker_mas_barato`, `aplicar_costos_a_compras` con regla de compra chica cara, `costo_proyeccion_mensual`, `rendimiento_neto` bruto/neto y marcas privadas `{{broker.*}}` / `{{costos.*}}` para IA sin fuga de nombres ni montos).
  - Subcomando `inversor costos`, `6` propiedades Hypothesis (`test_costos.py`), `1` prueba de minimización IA (`test_ia_minimizacion.py`), `8/8` golden con **0 diferencias** cuando no hay brokers elegidos, `mypy --strict` (`13/13`), y `329` pruebas en `verificar.ps1`.
- **E6 · API FastAPI, sesión y trabajos: hecha** y unida a `main`.
  - Reemplazo completo de `http.server` por FastAPI + `uvicorn`, con catálogo `problem+json`, sesión por canje único de `#k=` -> cookie `inversor_sesion_<puerto>` `HttpOnly; SameSite=Strict`, `Host` estricto `127.0.0.1:<puerto>`, CSRF (`Origin`, `Sec-Fetch-Site`, `X-Inversor: 1`, `Content-Type`), límites (100 KB y 5 SSE), CSP sandbox en `archivo.html`, y cierre de rutas legadas (`S-01` a `S-03`).
  - Migraciones 6 y 7 (`STRICT`, `trabajos`, `eventos_trabajo`, `comisiones_persona` + migración D-14, `auditoria` encadenada SHA-256, `preferencias`, `analisis_ia`, `secciones_ia`, `elecciones_variante`, `contadores_seguridad` y disparadores de historia protegida con D-07/D-08), registro JSON con redacción (`S-11`, `S-12`), puerto `PasarelaIA` + `PasarelaLegada` (`D-21`), análisis IA desacoplado en 7 secciones fijas y variante recalculada sin recalcular planes (`D-20`), gestor de trabajos en dos carriles (`calculo`, `ia`) con SSE, latidos cada 2 s y vigilante.
  - `codigo/openapi.json` exportado y verificado (`scripts/exportar_openapi.py --verificar`), interfaz actual actualizada al canje de `#k=` y tarjeta Actividad en vivo, `374` pruebas Python en `verificar.ps1` (`45` seguridad + API, `8/8` golden con grupo 8 autorizado), `6/6` contratos `import-linter`, `pip-audit` `0` hallazgos y `7/7` JS.
- **E7a · Ventana nativa, instancia única y arranque rápido: hecha** y unida a `main`.
  - Ventana nativa WebView2 sobre `pywebview` (AUMID `Inversor.Aplicacion`, ícono `.ico`, barra oscura DWM, pantalla de carga inmediata, geometría persistente con recentrado, confirmación de cierre con trabajo corriendo y cierre limpio ante `/api/v1/app/cierre`).
  - `Rutas` + detección de modos (`desarrollo`, `instalado`, `prueba`), mutex `CreateMutexW` por huella de carpeta `datos` + `local/instancia.json`, `faulthandler` -> `registro/fallos.log` y modo seguro tras 3 fallos consecutivos.
  - Eliminación completa de `vigia.py`, `/api/latido`, `/api/adios` y `/api/abrir`; endpoints `POST /api/v1/app/abrir-descargas` y `abrir-datos`; lanzador de desarrollo `software/Inversor.pyw` + `scripts/abrir_desarrollo.ps1`.
  - `31/31` pruebas de escritorio (`test_escritorio.py`, `test_reemplazo.py`, `test_procesos_reales.py` con `arranque_ms <= 2500`) y `verificar.ps1` en verde (`363 passed`, `6/6` `import-linter`, `14/14` `mypy`, `pip-audit` `0`, OpenAPI OK, `7/7` JS).
- **E7b · Instalador, actualizaciones y datos fuera del repositorio: hecha** y unida a `main`.
  - `velopack==1.2.161` en runtime + `vpk 1.2.161` fijado en `.config/dotnet-tools.json` + PyInstaller one-dir sin consola ni UPX (`empaquetado/inversor.spec`, `entrada.py`, `TERCEROS.txt`, `NOVEDADES.md` en `2.7.0`). Validado R-3 desde carpeta local.
  - Protección de esquema futuro (`ErrorEsquemaFuturo`), `ServicioActualizaciones` + `AdaptadorVelopack` con respaldo verificado (`antes-de-actualizar-a-<ver>`), importación por copia sin modificar el origen, `borrar_datos_y_claves` con confirmación `"BORRAR"`, rutas API `/api/v1/app/actualizacion*`, `/api/v1/importacion*`, `/api/v1/sistema/borrado-total`, OpenAPI verificado e interfaz mínima segura.
  - `scripts\empaquetar.ps1` (`156.73 MB`, `--autoprueba` en `1.372 s`), `scripts\probar_actualizacion.ps1` completo en verde (`InversorPrueba` `2.7.0-prueba.1 -> 2.7.0-prueba.2`, Setup `83.34 MB`, delta `0.57 MB`, esquema futuro `rc=2` y desinstalación preservando datos) y `verificar.ps1` (`372 passed`, `8/8` golden, `pip-audit` `0`, OpenAPI OK, `7/7` JS).
- **E8a · Secretos en Windows y pasarela de IA multiproveedor: hecha** y unida a `main`.
  - SDKs oficiales (`anthropic`, `openai`, `google-genai`, `keyring`), `AlmacenCredenciales` con `WinVaultKeyring` explícito (`D-38`, `8..1000` `S-09`), `ServicioPIN` (`scrypt(2**15,8,1)`, `contadores_seguridad` `S-06`, bloqueo exponencial) y `MigradorBovedaVieja` en solo lectura sobre `ia.bin` (`S-04`, `S-05`).
  - Migración `8` (`llamadas_ia` ampliada sin guardar contenido `respuesta IS NULL`, `cuota_ia`, `cache_ia` `STRICT`), `ConfigIA` (`codigo/config/ia.json` sin precios ni límites inventados), `PasarelaUnificada` (enrutador de 6 reglas, limitador RPM/TPM/RPD y aviso 80%, cortacircuito, reintentos con `Retry-After` y jitter, deduplicación, caché y telemetría 24h/30d).
  - 5 adaptadores SDK reales (`gemini` con `x-goog-api-key` sin `?key=` `S-11`, `claude` sin `BETA_RESPALDO` `D-28` y con `sesion_ant` `D-29`, `openai` `responses.create(..., store=False)`, `openrouter` HTTPS + `402`, `local` loopback + anti-DNS-rebinding `S-17`), retiro de `_legado_v1.py` / HTTP crudo de IA, endpoints `/api/v1/ia*` y `/api/v1/seguridad/pin*` con throttle 10s (`429`), OpenAPI actualizado y `verificar.ps1` en verde (`387 passed`, `61/61` comando §5, `8/8` golden, `6/6` `lint-imports`, `16/16` `mypy`, `pip-audit` `0`, `7/7` JS).
- **E8b · Análisis con IA rápido, por secciones y medido: hecha** y unida a `main`.
  - Migración `9` (`huella_foto`, `huella_config`, `huella_textos`, `analistas_de`, índice y tabla inmutable `resultados_analistas` `STRICT`), grafo paralelo en `aplicacion/ia.py` + `analisis_ia.py` (`explicar_planes` desde `t=0`, analistas en paralelo, estratega → variante → revisor, 5 redactores/verificadores por sección en paralelo incluyendo 7ma sección `costos`), foto compacta (`<= 8000` tokens + `prefijo_comun=1`), reutilización por huella (`0` llamadas) y `reutilizar_analistas`.
  - Subcomando `inversor evaluar-ia [--simulada]` (`14` §5.4) con 10 fotos sintéticas fijas (`10/10` aprobadas, `adoptar=SI`), `5/5` en `codigo/tests/ia_grafo`, golden `08` actualizado solo en las secciones IA autorizadas (`01`–`07` con `0` diferencias) y `verificar.ps1` en verde (`392 passed`, `OpenAPI OK`, `6/6 lint-imports`, `pip-audit 0`).
- **E9 · Base de la interfaz nueva (React 19 + TypeScript + Vite): hecha** y unida a `main`.
  - Proyecto `interfaz/` con dependencias cerradas (`07` §2), ESLint estricto (prohibido `innerHTML`, `dangerouslySetInnerHTML`, `eval`, hex en `.tsx`), Prettier, Vitest + MSW y Playwright sobre Edge headless (`software/web3/` con `INVERSOR_INTERFAZ=3`).
  - Tokens claro/oscuro (`08` §2), formato es-AR (`9/9` contra `formato_casos.json`), capa `api/` (`openapi-fetch`, `#k=`, `X-Inversor: 1`, `ErrorApi`, `EventSource`), 25 componentes base en `ui/`, marco `__raiz.tsx` accesible con `Ctrl+K`, preferencias locales/API y `/sistema/muestrario` solo con `INVERSOR_DEPURAR=1`.
  - Verificación integral en `verificar.ps1` (`18/18` Vitest, bundle inicial `193,66 KB` gzip `<= 250 KB`, `a11y.spec.ts` con **0** violaciones WCAG 2.2 AA en claro/oscuro y **0** CSP, `npm audit 0`, `392` pytest y OpenAPI OK).
- **E10 · Pantallas nuevas y retiro de la interfaz vieja: hecha** y unida a `main`.
  - Componentes de dominio (`Cifra` con procedencia, `Mosaico`, `ListaCompras`, `RegistroActividad` virtualizado a 10.000 eventos, `TarjetaProgreso`, `EstadoProveedorIA`, `SelectorBrokers`, `DesgloseCosto`, `AvisoActualizacion`) y gráficos SVG D3 con "Ver como tabla" y CSV BOM.
  - Todas las pantallas v3 (`EsteMes`, `InformeMes`, `Actividad`, `CostosBrokers`, `ArgentinaMundo`, `Acciones`, `Bonos`, `Pesos`, `Fondos`, `Planes`, `Proyecciones`, `Estrategias`, `Historial`, `Bienvenida` y `Sistema` en 6 pestañas) compilando a `software/web/` en `200,12 KB` gzip iniciales (`<= 250 KB`).
  - Retirados `software/web/motor.js`, archivos web anteriores, `INVERSOR_INTERFAZ` y `api/rutas/legado.py`; corregidos 2 HTTP 500 -> 422 en `api/rutas/planes.py`; migrados todos los tests a `/api/v1/*` (`8/8` golden con cambio autorizado en `07_api_actual.json`).
  - Verificación en verde: `scripts\verificar.ps1` (`391` pytest, `22/22` Vitest, `3/3` Playwright `a11y` + `e2e` cubriendo recorridos 1–11 y 14–17, `npm audit 0`), `0` ocurrencias de `innerHTML`/`dangerouslySetInnerHTML` y `Test-Path software/web/motor.js` == `False`.
- **E11 · Terminación visual: hecha** y unida a `main`.
  - Paleta `--s1..--s8`, `--gris1..2` alineada a `08` §2.3 y validada con `scripts/validar_paleta.py` en `verificar.ps1` (`claro: adj_sin=20.48, protan=11.78`, `oscuro: adj_sin=21.06, deutan=10.15`, con `"Ver como tabla"` verificado).
  - Íconos SVG/PNG/ICO ampliados (`scripts/iconos.py`, `herramientas/iconos.py` retirado): `.ico` con 10 tamaños `(16..256)`, `inversor-glifo.svg`, `inversor-maskable-512.png`, `empaquetado/instalador.png` (`600×360`) e `instrucciones/planes/iconos-revision.png`.
  - Hoja `@media print` en `base.css`, CSP con `require-trusted-types-for 'script'; trusted-types default` con política estricta cerrada y `interfaz/e2e/visual.spec.ts` (`20` capturas en `1280×820` y `1024×680`, claro y oscuro, deterministas con `maxDiffPixelRatio: 0.01`).
  - Verificación completa `scripts\verificar.ps1` en verde (`391` pytest, `22/22` Vitest, `4/4` Playwright `a11y` + `e2e` + `visual`, `npm audit 0`, `pip-audit 0`, `validar_paleta.py`).
- **E12 · Cartera real: hecha** y unida a `main`.
  - Migración 10 (`tenencias` ampliada, `importaciones_tenencias` con huella SHA-256 únicamente, `mapeos_importacion` `STRICT`), `cartera_repo.py`, dominio puro (`valuar_tenencias`, `rebalancear_con_flujo` con y sin ventas, `calcular_resultados_recomendaciones` a 1/3/6/12 meses).
  - `aplicacion/cartera.py` con autodetección `,`/`;` y descarte estricto de columnas personales (`titular`, `cuenta`, `cuit`, `dni`, etc.), endpoints `/api/v1/cartera*`, OpenAPI y tipos TS actualizados.
  - Pantalla `/cartera` (`Cartera.tsx`, `AsistenteImportarCsv.tsx` en 3 pasos, `GraficoDesvioDivergente.tsx` con "Ver como tabla", interruptor "Rebalancear también vendiendo" apagado por defecto).
  - Verificación integral `scripts\verificar.ps1` (`397` pytest, `5/5` Playwright incluido recorrido 12 `"tenencias"`, `22/22` Vitest), `test_aporte.py --hypothesis-profile=completo` (`2/2`), `test_privacidad_tenencias.py` y `test_golden.py` (`8/8` intacto).
- **E13 · Órdenes a PPI: excluida del alcance de Inversor 3** por decisión explícita del modo autónomo (no implementada).
- **E14 · Cierre, manual y versión `3.0.0`: hecha** y lista para publicación en `main`.
  - Versión subida a `3.0.0` en `codigo/inversor/__init__.py` (`pyproject.toml` dinámico + `uv.lock`), `NOVEDADES.md` encabezada por `## 3.0.0 · 08/12/2026`, `codigo/openapi.json` e `interfaz/src/api/esquema.d.ts` actualizados.
  - Documentación final reescrita para la versión 3 en español rioplatense: `instrucciones/07_manual_de_uso.md`, `instrucciones/14_como_quedo_v3.md` y `README.md`.
  - Verificación integral (`scripts\verificar.ps1`) y prueba de instalación/actualización diferencial (`scripts\probar_actualizacion.ps1`) en verde antes de publicar `3.0.0`.
- **Parche `3.0.1` (09/12/2026): hecho** en `main`.
  - Causa raíz resuelta (`a6dbe20`): `TarjetaProgreso` montaba `<Link>` fuera de `<RouterProvider>` al iniciar un trabajo, provocando `TypeError: Cannot read properties of null (reading 'stores')` (pantalla negra al pulsar "Generar informe").
  - Se movió `TarjetaProgreso` dentro de `__raiz.tsx`, se agregó seguimiento encadenado cálculo → IA y reconexión en `trabajos.tsx`, corrección de proveedor en `"Solo el análisis con IA"`, `LimiteErrores` en `main.tsx` y prueba E2E `recorrido 13b` en `interfaz/e2e/e2e.spec.ts`.

Sumado el mismo día, a pedido tuyo (dónde está cada cosa):

| Tema | Documento | Etapa |
|---|---|---|
| Instalador propio, actualizaciones automáticas (Velopack, canal en `publicaciones/`), sin terminal, datos en `%APPDATA%\Inversor` | `10_escritorio.md` (ADR-017 a ADR-020 en `02`) | E7a, E7b |
| Brokers (Balanz, Cocos, IOL, Bull, PPI, IEB), comisiones con fuente y rentabilidad neta | `13_brokers_y_comisiones.md` | E5b, E10 |
| Informe del mes con IA, recálculo explicado, IA más rápida sin bajar calidad, consola de Actividad | `14_informe_ia_y_actividad.md` | E6, E8b, E10 |
| **Pasarela de IA multiproveedor**: contratos, niveles gratuito y pago, limitador, reintentos con `Retry-After`, respaldo, caché, telemetría, 27 tareas atómicas | `15_pasarela_ia.md` | E8a |
| Pantallas nuevas y estados | `08_diseno_visual.md` §7.12 y §7.14 a §7.19 | E10 |

Para publicar versiones desde E7b hace falta instalar una vez el SDK de .NET 8 o posterior (hoy solo está el
runtime). Smart App Control está apagado en esta computadora (verificado el 08/12/2026), así que la firma del
ejecutable es opcional (E14).

### Auditoría previa a la ejecución (08/12/2026)

Antes de pasarle el protocolo a otro agente se auditó todo (documentos, código y entorno). El resultado está en
`instrucciones/13_estado_del_arte/16_auditoria_y_contratos.md`, que **manda sobre los documentos 00 a 15 donde
decide**; cada documento afectado ya quedó corregido con la referencia (`16` D-.., S-..).

- **Entorno verificado:** Python 3.14.6 en `.venv`; **`uv` no está instalado** (lo instalás vos antes de E0:
  `winget install --id astral-sh.uv -e`); el SDK de Anthropic trajo `httpx2` y no `httpx` (E0 fija un solo
  cliente HTTP con un ADR); Node 24 y npm; sin SDK de .NET (solo el runtime); 218 pruebas en verde en ~87 s.
- **39 decisiones cerradas (D-01 a D-39)**: entre ellas, prueba de humo en E0 (ventana, `keyring` y
  empaquetado con el Python elegido); `codigo/openapi.json` desde E6; tablas del análisis de IA desde E6;
  disparadores de historia compatibles con `guardar_corrida` y aprobación de una sola vez (`409 ya_aprobada`);
  eventos `latido` e `ia_avance` sin guardar; unidades (por ciento en archivos, fracción en la API); 7 secciones
  fijas de IA; puerto `PasarelaIA` ya en E6 para no refactorizar dos veces; Gemini sin búsqueda hasta un ADR;
  golden con una corrida de IA simulada; proveedor pago sin precio queda excluido (no puede saltar el tope).
- **Contratos cerrados (§2):** catálogo de errores `problem+json` con código y estado HTTP (los `429`, `503` y
  `529` de los proveedores nunca llegan como error HTTP local: quedan en el análisis y la telemetría); trabajos,
  eventos y SSE; informe; secciones, variante y análisis; tipos de la pasarela; estado de IA; sesión y PIN;
  actualización; costos; órdenes; y el DDL completo de las migraciones 5 a 11.
- **24 blindajes de seguridad (S-01 a S-24).** Tres son **agujeros del servidor actual** que se cierran en E6:
  `GET /api/sesion` entrega el token con solo poner la cabecera `Host` correcta, y `/api/ia/preguntas` y
  `/api/estado` responden sin sesión. Otros: la migración de la bóveda no reescribe `ia.bin` y distingue "PIN
  incorrecto" de "DPAPI roto"; contador de intentos fuera del alcance de la API; backend de `keyring` fijo en
  el ejecutable; tokens de PPI solo en memoria; órdenes sin envíos duplicados, con conciliación al reiniciar y
  previsualización que vence a los 120 s.
- **Orden y riesgos (§4):** E0 → E1 → … → E14 con lo que se congela en cada etapa; 10 riesgos con su mitigación
  (los mayores: `pywebview`/`pythonnet` con 3.14, PyInstaller, Velopack con carpeta local, SQLite con cuatro
  escritores, API real de PPI).
- **Verificación (§5):** cada etapa termina con
  `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1` y el comando propio de su fila
  (por ejemplo, E6: pruebas de seguridad y de la API, `exportar_openapi.py --verificar` y golden).

Lo que hacés vos antes de empezar: instalar `uv` (antes de E0) y el SDK de .NET (antes de E7b).

### Parche 3.0.2 (09/12/2026)

- Tolerancia en `repositorios.py` (`ultima_corrida`/`leer_corrida`), `a_momento` y `corrida_a_informe_api` ante filas `{}`, fechas legadas (`DD/MM/YYYY`), listas nulas y `NaN`/`Inf`.
- Nuevo endpoint autenticado `GET /api/v1/sistema/registros` con buffer en memoria y lectura de `registro/inversor.log`, todo redactado (`ManejadorMemoria` / `leer_registros_recientes`), más la vista `Registros` en la app.
- Textos de interfaz adaptados a flujo a demanda (**Resumen actual**, **Informe completo**, **Generar informe a demanda**).

### Parche 3.0.3 (09/12/2026)

- `useUltimoInforme()`, `EsteMes.tsx` y `Planes.tsx` convierten `404 no_encontrado` / `sin_informe` en `null` para mostrar `<EstadoVacio>` en todas las pantallas dependientes cuando aún no hay informes o planes (`recorrido 1` E2E ampliado a 9 rutas).
- `errores.py` captura `ErrorConfiguracion` como HTTP `422 validacion` en lugar de `500`; `comisiones_repo.migrar_desde_perfil` tolera UTF-8 BOM y JSON inválido sin frenar el inicio; `listar_informes` y `rutas/analisis.py` usan `a_fecha_segura`; `rutas/planes.py` tolera paquetes sin `huella`.

### Parche 3.0.4 (09/12/2026)

- `AdaptadorGemini`: separa búsqueda web (`GoogleSearch`) de `response_mime_type`/`response_json_schema`, limita `ThinkingConfig` a series `gemini-3`/`gemini-4` y filtra `listar_modelos()` por `generateContent`.
- `PasarelaUnificada`, `clasificar_http`, `analisis_ia.py` y `rutas/ia.py`: logging estructurado en `inversor.ia`, auto-ajuste y recuperación `404` hacia modelos reales (`elegir_modelo_disponible`), detalle real de errores en `ErrorIA`, tope HTTP de `60 s` por llamada y `IaTab.tsx` poblado con modelos vivos.
- `Pasos.tsx`, `AsistenteImportarCsv.tsx` y `Bienvenida.tsx`: estado `"actual"` (`CircleDot`) en pasos interactivos para quitar el spinner infinito de "En curso".

### Parche 3.0.5 (09/12/2026)

- `codigo/config/ia.json`: precios oficiales con fuente (`ai.google.dev/gemini-api/docs/pricing`, `2026-12-09`) para `gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`, `gemini-flash-latest` y `gemini-pro-latest` en `paid_tier`.
- `gemini.py`, `pasarela.py`, `dependencias.py` y `analisis_ia.py`: priorización de `gemini-2.5-*` y `modelos[:30]`, log y detalle de `motivos_descarte` cuando `candidatos` queda vacío, prioridad de ruta para el proveedor elegido y propagación del modelo real a `Sesion`.

### Parche 3.0.6 (09/12/2026)

- `IaTab.tsx`: carga automática de `GET /api/v1/ia/proveedores/{proveedor}/modelos` mediante `TarjetaProveedorConModelos` al abrir **Sistema → Configuración → IA**.
- `api/rutas/ia.py`: `listar_modelos_proveedor` combina modelos en vivo + modelos de catálogo de `ia.json` y respalda con catálogo ante fallos temporales.

### Parche 3.0.7 (09/12/2026)

- `ExcepcionLLM(Exception)` en `adaptadores/ia/proveedores/comun.py` y los 5 adaptadores (`gemini`, `claude`, `openai`, `openrouter`, `local`) para evitar `TypeError: exceptions must derive from BaseException`; `PasarelaUnificada.probar(generar=True)` con `esfuerzo="bajo"` y `max_tokens_salida=256`.
- `modelos_orden.py`, `buscar_modelo_config` y precios citados en `codigo/config/ia.json` para series Gemini vigentes; sincronización y persistencia automática en `ia_usuario.json` desde `/modelos`, `probar()` y recuperación en caliente, más botón **Actualizar modelos** en `EstadoProveedorIA.tsx`/`IaTab.tsx`.
- Registro integral de errores `4xx`/`5xx` en `api/errores.py`, fallos de IA en `pasarela.py`/`rutas/ia.py`, endpoint autenticado `POST /api/v1/sistema/registros/cliente` con hooks frontend (`registroCliente.ts`, `main.tsx`, `Aviso.tsx`) y orden cronológico en `leer_registros_recientes()`.

### Parche 3.0.8 (09/12/2026)

- `AdaptadorGemini`: piso de `max_output_tokens` (`16384` / `24576`) para modelos con razonamiento (`gemini-2.5`/`3`/`4`), `_ESFUERZO_A_NIVEL` acotado (`LOW`/`MEDIUM`) y logging de uso/pensamiento ante `MAX_TOKENS`; `PasarelaUnificada` duplica `max_tokens_salida` si reintenta tras corte por largo.
- `analisis_ia.py` y `Actividad.tsx`: eventos `seccion_lista` con `nivel="error"`, `motivo` y texto legible ante fallos, más enlace directo **Ver registros técnicos**.

### Observatorio económico · E24 (09/12/2026)

- **Fuentes e ingesta de noticias (sin IA):** catálogo de 17 ejes (`codigo/config/ejes_economicos.json`), parámetros (`observatorio.json`), `fuentes_noticias.json` con 7 fuentes oficiales verificadas activas (`bcra_comunicaciones_a`, `fed_prensa`, `bls`, `bea`, `eia`, `bce`, `bcb_brasil`), saneamiento de texto (`S-35`), lector XML endurecido (`xml_seguro`), `ClienteHttp.solicitar_bytes` sin cookies ni redirecciones fuera de `host_permitidos`, `robots.txt` con caché 24 h, extractores HTML, migración `12` (`M-O1`: `documentos`, `clasificaciones` y `trabajos` con `ingesta_noticias`), clasificador determinista por 17 ejes + tickers, controles de calidad, purga tras 36 meses, CLI `inversor noticias actualizar|estado` y actualización de `codigo/openapi.json` e `interfaz/src/api/esquema.d.ts`.

### Observatorio económico · E25 (10/12/2026)

- **Base de conocimiento y dossier (sin IA):** `agenda.json` y `construir_agenda()` combinando eventos oficiales y pagos derivados de `bonos.json`, agrupación determinista de historias (`72 h` / Jaccard `>= 0.5` invariante a permutaciones), intensidad sin lookahead, armado de `dossier` para perfiles `normal` (`1800` tok) y `compacto` (`1000` tok) con neutralización S-35 ampliada (`<sistema`/`</sistema`), descarte de medios `sin_eje`, migración `13` (`dossiers` + consultas de búsqueda y menciones por ticker), gancho no bloqueante en corrida mensual, CLI `inversor noticias dossier` y nuevo grupo golden `09_observatorio.json` (sin modificar `01..08`).

### Observatorio económico · E26 (10/12/2026)

- **Lector de noticias y cifras citadas (IA simulada):** `TipoTarea.LECTOR_NOTICIAS` y ruta `lector_noticias`, modelos Pydantic estrictos y esquema `entregar_hechos`, verificación textual pura en `dominio/observatorio/citas.py` (citas literales normalizadas, excepción de cifras citadas literales con descarte `cifra_sin_cita`, degradación de confianza/tipo), extensión de `completar()` para referencias `[[...]]`, migración `14` (`hechos` + índice `hechos_por_bloque`), `aplicacion/observatorio_ia.py` con reutilización por bloque sin re-llamar al proveedor y reparación única vía `reparar_salida`, más evaluación del lector integrada en `inversor evaluar-ia --simulada`.

### Observatorio económico · E27 (09/12/2026)

- **Pensador, crítico y grafo integrado (IA simulada):** migración `15` (`tesis` + sección `vision`), `dominio/observatorio/tesis.py`, `aplicacion/observatorio_ia.py::pensar_sobre_dossier()` (pensador → crítico → 1 corrección → limpieza de texto y evidencia), grafo de `analisis_ia.py` corriendo el Observatorio en paralelo con los analistas, estratega con evidencia obligatoria y marca `contradice_tesis` informativa cuando hay tesis, revisor con el escenario adverso.
- **Cerrada y unida a `main`:** golden actualizado (solo `08_corrida_ia_simulada.json`, 6 campos autorizados por `15/05`§6), capturas visuales regeneradas (`este-mes-*` y `sistema-ia-*`), `scripts\verificar.ps1` completo en verde (`12/12`). Detalle en `instrucciones/planes/2026-12-09-v3-e27-pensador-critico-grafo.md`.

### Observatorio económico · E28 (10/12/2026)

- **Seguimiento de señales (sin IA):** `dominio/observatorio/seguimiento.py` (`evaluar_senal` sin mirar el futuro vía `disponible_en()` y ventanas de σ anteriores a `fecha_tesis`, `tablero_aciertos` descriptivo), migración `16` (`senales`, `evaluaciones_senal`, copia idempotente desde `tesis.contenido_json`), `evaluar_senales_vencidas()` en `aplicacion/observatorio.py`, gancho `evaluar_seguimiento_fn` en la corrida mensual (antes del análisis con IA), CLI `inversor noticias seguimiento` y marcas `{{seg.<codigo>.cambio}}` para el pensador.
- **Cerrada y unida a `main`:** sin cambios de golden, OpenAPI ni capturas visuales (código de backend/CLI puro); `589` pytest y `scripts\verificar.ps1` completo en verde (`12/12`). Detalle en `instrucciones/planes/2026-12-10-v3-e28-seguimiento-senales.md`.

### Observatorio económico · E29 (10/12/2026)

- **API e interfaz:** API REST `/api/v1/observatorio/*` (estado, historias, documento, tesis + historial, señales, aciertos, agenda, fuentes con alta/baja y validación S-38 de URL pública https), capa `deps.*` sin importar adaptadores directo (`lint-imports` 6/6). Pantalla `Observatorio.tsx` con 6 pestañas (Hoy, Visión de la IA, Escenarios y señales, Agenda, Historial, Fuentes), nota de hecho con cita y enlace externo seguro, grupo de navegación nuevo en la barra lateral.
- **Cerrada y unida a `main`:** `622` pytest (golden intacto), `scripts\verificar.ps1` completo en verde (`12/12`), `9/9` Playwright (a11y WCAG 2.2 AA, recorrido e2e nuevo, 8 instantáneas de pestañas), `26/26` Vitest. Las 9 integraciones de `04 §6.3` en pantallas existentes quedan documentadas como pendientes (requieren una capacidad de consulta nueva en el backend). Detalle en `instrucciones/planes/2026-12-10-v3-e29-api-e-interfaz.md`.

### Observatorio económico · E30 (10/12/2026)

- **Modelo local y cierre:** aviso fijo de `OLLAMA_CONTEXT_LENGTH` en `Sistema → IA → Local` (solo con el proveedor local activo); pruebas de perfil compacto (16k de entrada) y de corte de contexto con clientes simulados; 6 casos de evaluación del Observatorio (inyección, cifras, rumor, contradictorio entre fuentes, vacío, largo) sumados a `inversor evaluar-ia --simulada`; medición de tiempos del pipeline con IA simulada (despreciable frente a los presupuestos de `15/03`§8, la latencia real del proveedor queda pendiente de medir con una llamada paga); sección nueva "7. Observatorio económico" en el manual de uso.
- **Cerrada y unida a `main`:** `scripts\verificar.ps1` completo en verde y `inversor evaluar-ia --simulada` con los 6 casos aprobados. Detalle en `instrucciones/planes/2026-12-10-v3-e30-modelo-local-y-cierre.md`. Cierre de toda la ampliación en `instrucciones/planes/informe_final_observatorio.md`.

### Post-E30 · Pedido directo en el chat (10/12/2026)

- **Catálogo de fuentes sin feeds fantasma y progreso en vivo de "Actualizar noticias":** se sacaron 7 fuentes oficiales sin RSS verificable (`22` → `15`); el widget flotante de progreso ahora también sigue la ingesta de noticias en vivo.
- **Aviso legal dentro de la app, antes de usarla:** copia del aviso legal a `AVISO_LEGAL.md` (raíz, antes de lo previsto para `E23`, porque la persona va a publicar el repositorio como público) y gate bloqueante (`AvisoLegalGate`) que exige aceptar el aviso antes de ver cualquier pantalla, guardado como preferencia versionada (`aviso_legal_version`). Detalle en `decisiones_autonomas.md`.

### IA local adaptativa en 1 clic + rediseño visual Fintech + Protocolo IA v2.0 (15/12/2026)

- **Detección automática de hardware y perfiles GPU/CPU:** `codigo/inversor/adaptadores/ia/local_gestor.py` detecta GPU NVIDIA (`nvidia-smi`), VRAM, hilos de CPU y RAM física (`GlobalMemoryStatusEx`), clasificando al equipo en `gpu_alta` (`qwen3:14b`, `gemma3:12b`, `deepseek-r1:14b`, contexto `16K`), `gpu_media` (`qwen3:8b`, `gemma3:4b`, `deepseek-r1:8b`, `12K`) o `cpu_estandar` para notebooks i7 con 16 GB de RAM sin GPU (`qwen3:8b`, `gemma3:4b`, `qwen3:4b`, `8K`), además de mostrar el catálogo completo si la persona quiere elegir otro manualmente.
- **Instalación y descarga automática en 1 clic con progreso por etapas:** `POST /api/v1/ia/local/preparar` (`instalar_ollama_auto=True` por defecto) descarga el instalador oficial de Windows (`OllamaSetup.exe`), verifica cabecera `MZ`, instala silenciosamente a nivel usuario (`/VERYSILENT /NORESTART`), levanta `ollama serve` con GPU o CPU según corresponda, descarga el modelo por `/api/pull` y lo activa con barra de progreso en 4 etapas dentro de `PanelIALocal.tsx`.
- **Corrección integral de ejecución local en Ollama y aislamiento sin fuga a terceros:**
  - `dependencias.py::crear_pasarela_ia(proveedor="local")` aísla rutas y `respaldo_general` exclusivamente en `["local"]` (salvo `permitir_respaldo_externo=True`), quita `"busqueda_web"` de `ruta.requiere` en los 4 analistas para que no salte a Gemini Flash, y amplía `max_espera_turno_s`.
  - `analisis_ia.py` serializa los ejecutores (`max_workers=1`) en modo local para no vencer timeouts esperando cola en `concurrencia=1`; `pasarela.py` amplía el tope por llamada local a `240s`.
  - `comun.py::extraer_json_texto()` limpia `<think>...</think>` y usa `raw_decode` sin romperse ante `{{marca}}`; `local.py` añade `think=False` en `qwen3`, `keep_alive`, `temperature=0.3` y respaldo `json_schema -> json_object -> texto JSON`.
- **Protocolo de Invocación Agéntica Financiera v2.0:** nuevo módulo `codigo/inversor/aplicacion/protocolo_ia.py` documentado en `instrucciones/16_protocolo_invocacion_ia.md` con rol especialista bursátil BYMA/CEDEARs/bonos/letras/ETFs, matriz riesgo bajo/moderado/mediano-alto × corto/mediano/largo plazo, meta mínima de rendimiento real positivo sobre inflación y disciplina estricta de marcas `{{...}}`.
- **Rediseño visual Fintech (Fey × Mercury × Copilot Money):** nuevos tokens en `interfaz/src/estilos/tokens.css` y `base.css` (fondo profundo `#07090f`, tarjetas `#0f131c`, primario `#2563eb`, bordes hairline `#1f2737`, tipografía tabular `font-bold tracking-tight`), reemplazo del cartel naranja gigante de avisos en `EsteMes.tsx` por la barra colapsable `BandaAvisosDatos.tsx` con traducción humana por fuente y detalle técnico plegable, mejoras en `Alerta.tsx`, `Tarjeta.tsx`, `Tabla.tsx`, `ResumenRiesgo.tsx`, `ListaCompras.tsx`, `BarraAsignacion.tsx`, `Mosaico.tsx`, `CampoMonto.tsx`, `Boton.tsx` y barra lateral/cabecera translúcida en `__raiz.tsx`. Capturas visuales de Playwright regeneradas y validadas con 0 violaciones WCAG 2.2 AA. Detalle completo en `instrucciones/planes/2026-12-15-rediseno-visual-e-ia-local-auto.md` y `instrucciones/16_protocolo_invocacion_ia.md`.

### Inversor v4 + Rediseño E31 + Línea de Tiempo E32 (17/12/2026 · ramas en curso, sin unir a `main` ni publicar)

- **Estado de ramas:** trabajo completo en cadena desde `v3/e31-rediseno-interfaz` → `v3/e32-progreso-ia` → `v4/f01-fundaciones` … `v4/f08-cierre` (`main` intacto en `77aca27`; sin `git push` ni publicación en `publicaciones/`).
- **Rediseño E31 (`v3/e31-rediseno-interfaz`) + Línea de Tiempo E32 (`v3/e32-progreso-ia`):**
  - Tokens y superficies actualizados (`--sombra-1: none`, `--sombra-flotante` solo en capas flotantes, foco visible en `forced-colors`, atajo `N` para abrir `Generar informe`, colapso de barra lateral unificado, versión sin hardcodear y diccionarios en `TEXTOS`).
  - Componentes `KpiCard`, `Tabla` financiera, gráficos D3 con crosshair y tabla accesible, estimación previa `P50`/`P85` (`GET /api/v1/ia/estimacion`), línea de tiempo viva/persistida (`LineaTiempoIA`), recalibración intra-corrida y timeout adaptativo para Ollama local.
- **Inversor v4 · Fases 1–8 (`v4/f01-fundaciones` a `v4/f08-cierre`, sin PPI):**
  - **Fase 1 (`v4/f01-fundaciones`):** consolidación en 5 hubs (`Decidir hoy`, `Mi cartera`, `Mercados`, `Estrategia y futuro`, `Observatorio y sistema`) con redirecciones desde rutas v3, barra superior de `48 px`, `SelectorMoneda`, `IndicadorDatos` (`GET /api/v1/salud/datos`), `etiquetas.ts`/`metricas.ts` y regla ESLint anti-`snake_case`.
  - **Fase 2 (`v4/f02-evidencia`):** catálogo citable (`aplicacion/evidencia.py`), esquema de propuestas v2, reparación única, `construir_detallado`, migración 17 (`propuestas_ia`, `consultas_ia`, `aprobaciones_decision`), SSE `propuesta_lista` y `GET /api/v1/decidir/propuestas`.
  - **Fase 3 (`v4/f03-motor`):** `compras_con_costos.py`, `scripts/exportar_vectores_motor.py` (`3.000` vectores + paso `[13]` en `scripts\verificar.ps1`), motor TS determinista (`interfaz/src/motor/` sobre `BigInt`, paridad `6/6` al centavo, `p95 < 50 ms`) y `GET /api/v1/decidir/contexto`.
  - **Fase 4 (`v4/f04-decidir`):** `DecidirHoy.tsx` en 3 pasos con recálculo instantáneo local, tarjetas de propuestas aplicadas/acotadas/contradictorias, `PanelEvidencia`, `BarraLimites`, `FilaKpiDecision`, `POST /api/v1/decidir/aprobaciones` con autoridad Python (`409` ante contexto vencido o divergencia) y `recorrido 19` E2E.
  - **Fase 5 (`v4/f05-consultas`):** `PreguntaleIA.tsx`, saneamiento estricto sin montos (`consulta_ia.py`, 27 casos), migración 18, trabajo SSE `consulta_ia` y tablero de presupuesto y calidad (`GET /api/v1/ia/calidad`, `PresupuestoIA.tsx`).
  - **Fase 6 (`v4/f06-cartera`):** `dominio/ordenes/limites.py`, migración 19 (`lotes_orden`, `ordenes_v4`, `eventos_orden`), `aplicacion/ordenes.py` (`ppi_* -> 403`), `Ordenes.tsx`/`LoteOrdenes.tsx` en `CarteraHub`, `Pasar a órdenes` desde `DecidirHoy`, topes en `PerfilTab.tsx` y `"Sin dato"` explícito en costos sin arancel.
  - **Fase 7 (`v4/f07-renta-fija`):** migraciones 20–21 (`instrumentos`, `verificaciones_cronograma`, `seguimiento_recomendaciones`), renta fija ampliada (`indexados.py`, `duales.py`, `dollar_linked.py`) sin cronogramas inventados (`sin_cronograma` cuando falta prospecto), estrategias `carry_pesos` + `valor_bonos` (parámetros fijados de antemano) + `reparto_igual`, seguimiento real 1/3/6/12 meses en US$ CCL con flujos (`GET /api/v1/seguimiento`) y pestañas `Pesos, CER y ON` + `Seguimiento`.
  - **Fase 8 y Cierre (`v4/f08-cierre`, solo Pulido y cierre, sin PPI):** eliminación de `EsteMes.tsx`, barrido final de tokens/sombras/etiquetas, regeneración e inspección de las 30 capturas visuales, compilación de `software/web/`, actualización de manual/estado/novedades e informe final [`instrucciones/planes/informe_final_v4.md`](instrucciones/planes/informe_final_v4.md).
- **Pendientes humanos:**
  1. Colocar `InterVariable.woff2`, `JetBrainsMono-Variable.woff2` y sus archivos `OFL.txt` en `interfaz/public/fuentes/` si se desean fuentes locales empaquetadas (`ADR-002`; hoy el sistema usa las pilas de sistema sin descargas en tiempo de build/ejecución).
  2. Completar `referencias_broker.json` y prospectos verificados en `codigo/config/bonos.json["instrumentos_ampliados"]` para pasar los bonos `sin_cronograma` a `analizado`.
  3. Opcional: decidir si unir ramas a `main`, publicar `4.0.0` (`scripts\publicar.ps1`) o encarar PPI (excluida del alcance v4 por instrucción explícita).

### Punto de retomada previo (17/12/2026) — histórico de Fases 1–7

- **Inversor v4 · Fase 7 (`v4/f07-renta-fija`):** completada y verificada (`scripts\verificar.ps1` `13/13 OK`, `732` pytest, `68` Vitest, `10` Playwright, `7 kept` en `import-linter`, golden intacto). Implementadas migraciones 20–21 (`instrumentos`, `verificaciones_cronograma`, `seguimiento_recomendaciones`), cálculo extendido (`indexados.py`, `duales.py`, `dollar_linked.py`), instrumentos sin prospecto en `sin_cronograma`, parámetros de `carry_pesos`/`valor_bonos` fijados en commit separado antes del backtest (`0e86aba`), `reparto_igual`, `evaluar_pendientes` 1/3/6/12 meses en US$ CCL con flujos y pestañas `Pesos, CER y ON` + `Seguimiento`. Informe en `instrucciones/planes/2026-12-17-v4-f07-renta-fija.md`.
- **Inversor v4 · Fase 6 (`v4/f06-cartera`):** completada y verificada (`scripts\verificar.ps1` `13/13 OK`, `711` pytest, `66` Vitest, `10` Playwright, `7 kept` en `import-linter`, golden intacto). Implementado checklist manual de órdenes sin PPI (`dominio/ordenes/limites.py`, migración 19 con `lotes_orden`, `ordenes_v4`, `eventos_orden`, `/api/v1/ordenes/*` con `403` para `ppi_*`, `Ordenes.tsx`/`LoteOrdenes.tsx` en `CarteraHub`, `Pasar a órdenes` desde `DecidirHoy`, `limites_ordenes` en `PerfilTab.tsx` y `"Sin dato"` en costos). Informe en `instrucciones/planes/2026-12-17-v4-f06-cartera.md`.
- **Inversor v4 · Fase 5 (`v4/f05-consultas`):** completada y verificada (`scripts\verificar.ps1` `13/13 OK`, `706` pytest, `64` Vitest, `10` Playwright, `7 kept` en `import-linter`, golden intacto). Implementado "Preguntale a la IA" (`consulta_ia.py`, saneamiento en servidor con 27 casos, catálogo `consultas_ia.json`, rol `consultor`, trabajo SSE `consulta_ia`, rutas `/decidir/consultas`, `PreguntaleIA.tsx`) y tablero de presupuesto y calidad (`GET /api/v1/ia/calidad?meses=3`, `PresupuestoIA.tsx`). Informe en `instrucciones/planes/2026-12-17-v4-f05-consultas.md`.
- **Inversor v4 · Fase 4 (`v4/f04-decidir`):** completada y verificada (`scripts\verificar.ps1` `13/13 OK`, `676` pytest, `61` Vitest, `10` Playwright, `7 kept` en `import-linter`, golden intacto). Implementado flujo completo de "Decidir hoy" en 3 pasos con recálculo instantáneo local sin red, tarjetas de propuestas aplicadas/acotadas/contradictorias con `PanelEvidencia`, `BarraLimites`, `FilaKpiDecision`, `LineaTiempoIA` en vivo, `POST /api/v1/decidir/aprobaciones` con autoridad Python (`409` ante contexto viejo o divergencia), limpieza de `"s/d"` visible y `recorrido 19` E2E en los 5 hubs. Informe en `instrucciones/planes/2026-12-17-v4-f04-decidir.md`.
- **Inversor v4 · Fase 3 (`v4/f03-motor`):** completada y verificada (`scripts\verificar.ps1` `13/13 OK`, `673` pytest, `56` Vitest, `9` Playwright, `7 kept` en `import-linter`, golden intacto). Implementados `compras_con_costos.py` (modos de rebalanceo y costos reales), `scripts/exportar_vectores_motor.py` (`3.000` casos con paso `[13]` en `verificar.ps1`), motor TS puro (`interfaz/src/motor/*` con `Dec` sobre `BigInt`, paridad `6/6` al centavo y rendimiento `p95 < 50 ms`) y `aplicacion/contexto_decision.py` + `GET /api/v1/decidir/contexto`. Informe en `instrucciones/planes/2026-12-17-v4-f03-motor.md`.
- **Inversor v4 · Fase 2 (`v4/f02-evidencia`):** completada y verificada (`scripts\verificar.ps1` `12/12 OK`, `666` pytest, `evaluar-ia` `10/10` + `6/6`, golden intacto). Implementado catálogo citable (`aplicacion/evidencia.py`), `esquema_proponer` v2 (`esquema_enum` por proveedor), reparación única `estratega_evidencia` respetando tope de gasto, `construir_detallado`, migración 17 (`propuestas_ia`, `consultas_ia`, `aprobaciones_decision`), SSE `propuesta_lista` y `GET /api/v1/decidir/propuestas`. Informe en `instrucciones/planes/2026-12-17-v4-f02-evidencia.md`.
- **Inversor v4 · Fase 1 (`v4/f01-fundaciones`):** completada y verificada (`scripts\verificar.ps1` `12/12 OK`, `659` pytest, `49` Vitest, `9` Playwright). Arquitectura de interfaz consolidada en 5 hubs + redirecciones desde rutas v3, barra superior de 48 px con `SelectorMoneda` e `IndicadorDatos` (`GET /api/v1/salud/datos`), tema oscuro por defecto, chip `Sin dato` en `Cifra`, diccionario humano + regla ESLint anti-`snake_case`. Informe en `instrucciones/planes/2026-12-17-v4-f01-fundaciones.md`.
- **Último estado verificado previo (15/12/2026):** IA local adaptativa (GPU + notebook CPU) en 1 clic + rediseño visual Fintech + observatorio completo + `dist/Inversor/Inversor.exe` (`3.1.0`) empaquetado.
- **Pendientes humanos:**
  1. Confirmar si querés publicar `3.1.0` en `publicaciones/` (`scripts\publicar.ps1`) para actualizar el instalador Velopack `Inversor-estable-Setup.exe` (la última publicada en `publicaciones/` es `3.0.8`).
  2. Probar en vivo el botón **"Instalar Ollama y descargar ..."** desde `Generar informe` o `Sistema → IA → Modelos locales gratis`.
  3. Opcionales previos: las 9 integraciones menores de `04 §6.3`, medir latencia real de IA paga y E13 (órdenes a PPI, excluida).
- **Contexto técnico y decisiones tomadas:** ver `instrucciones/planes/2026-12-15-rediseno-visual-e-ia-local-auto.md`, `instrucciones/planes/avance_v3.md` y `instrucciones/planes/decisiones_autonomas.md`.

## Inversor 5 · versión 3.2.0 (18/12/2026)

Los planes se eligen y se miden en pesos reales contra la inflación; un plan no se recomienda si pierde contra la inflación o contra la
liquidez; los bonos CER entran solos; aprobar una decisión crea el plan que se sigue en «Mi plan» con seguimiento mensual contra el
INDEC. `main` incluye todo, sin push; `scripts\verificar.ps1` 13/13; **sin publicar**. Qué falta y qué decide la persona:
`instrucciones/planes/avance_v5.md` (sección «Cierre») y `decisiones_autonomas.md` (V5-1 a V5-74).

## 18/12/2026 · versión 3.3.0 (sin publicar)

Hecho: estudio económico profesional en el Observatorio (ocho módulos, economista jefe, comité y controles), selector de motor con el
modelo local en las pantallas de IA, datos macro que se bajan solos (IPC de EE. UU., EMAE, IPC nacional, desocupación) y la inflación
de EE. UU. de los planes sin carga manual. Detalle en `instrucciones/planes/avance_v5.md`.

Sin comprobar: las fuentes nuevas contra la red real, un estudio con IA real o con el modelo local, y la publicación.

### Inversor 7 · diseño (19/12/2026)

3.3.0 publicada localmente y subida a GitHub (`main`, tag `v3.3.0`, release en borrador sin el instalador adjunto).
Diseño de la próxima tanda en `instrucciones/planes/inversor7_fuentes_brokers_decidir_y_diseno.md` (fuentes propias que no
se activan, feeds verificados, tarifas de brokers automáticas, «Decidir hoy» que compra según el plazo, tarjeta de ganancia
esperada y design system v6). Instrucciones para desarrollarlo en `instrucciones/planes/handoff_sonnet_inversor7.md`.

## 21/12/2026 · Inversor 7, versión 3.4.0

Hecho (G22 a G28): fuentes propias que se activan y feeds verificados; «Decidir hoy» según el plazo; ganancia esperada en
pesos, comparación entre brokers y tarifas de IOL, PPI y Bull que se leen solas; design system v6; «Decidir hoy» en tres
zonas y procedencia en cada cifra. Detalle en `instrucciones/planes/avance_v5.md`; decisiones V5-94 en adelante.

Sin comprobar: las páginas de tarifas y las fuentes nuevas contra la red real; la app instalada en uso.

Espera a la persona: permiso para bajar las fuentes Inter y JetBrains Mono; confirmar si la página pública de tarifas de
PPI cuenta como «llamar a PPI» (V5-144); mirar la letra más grande (V5-158); un ADR si quiere leer el tarifario en PDF.

Publicada la 3.4.0 el 21/12/2026: commit `fc2c9ae`, tag `v3.4.0`,
<https://github.com/agustinlacorazza/asistente-inversor/releases/tag/v3.4.0>.

## 21/12/2026 · G29, versión 3.5.0

Hecho: la regla de la chance máxima ya no se ignora (se elige el reparto más prudente y se avisa; «Más riesgo» no queda más
riesgoso que «Moderado») y el costo de comprar y vender se reparte en 24 meses (`tenencia_costo_meses`). Auditoría de
estrategias en `instrucciones/planes/auditoria_estrategias/`; informe en `instrucciones/planes/2026-12-21-g29-informe.md`;
decisiones V5-165 a V5-170. `scripts\verificar.ps1` 13/13.

Sin comprobar: con datos reales; la prueba histórica se vuelve a correr en el próximo informe. Sigue sin mostrarse el
múltiplo de la prueba histórica como número en «Planes» ni en «Decidir hoy».

Publicada la 3.5.0 el 21/12/2026: commit `2bfcb65`, tag `v3.5.0`,
<https://github.com/agustinlacorazza/asistente-inversor/releases/tag/v3.5.0>.
