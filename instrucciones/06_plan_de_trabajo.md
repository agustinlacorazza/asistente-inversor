# 06 · Plan de trabajo y prompts para Sonnet

Una etapa por sesión de Claude Code. Al empezar cada sesión, pega el prompt de la etapa. Al terminarla, revisa los criterios de aceptación, corre los tests y haz un commit antes de pasar a la siguiente.

Prompt de cierre útil para cualquier etapa:
> Antes de terminar: corré `uv run pytest` y `uv run ruff check`, mostrame la salida, decime qué quedó pendiente y actualizá `ESTADO.md` con lo hecho en esta etapa.

---

## Etapa 0 · Proyecto base (½ día)

**Prompt**
> Leé `CLAUDE.md` y todos los archivos de `especificacion/`. Vamos a construir el sistema por etapas; esta es la Etapa 0. Creá el proyecto con `uv` (Python 3.12), la estructura de carpetas de `02_arquitectura_y_datos.md`, `pyproject.toml` con ruff, pytest y las dependencias mínimas (httpx, pydantic, pyyaml, typer, pandas, numpy, jinja2, streamlit, plotly, anthropic), `.gitignore` (excluir `datos/`, `.env`, `informes/`), `.env.example`, `config/*.yaml` con valores de ejemplo, el CLI `inversor` con los subcomandos vacíos, y `ESTADO.md`. Inicializá git. No implementes lógica todavía.

**Aceptación**: `uv run inversor --help` lista los subcomandos; `uv run pytest` corre (aunque haya 0 tests); git con primer commit.

## Etapa 1 · Datos (2–3 días)

**Prompt**
> Etapa 1 según `02_arquitectura_y_datos.md`. Implementá `fuentes/http.py` (reintentos con backoff, caché en disco con TTL, timeout, User-Agent genérico) y un módulo por fuente: BCRA v4, ArgentinaDatos, data912, BYMA, DolarApi, Yahoo. Cada respuesta se valida con pydantic. Creá el esquema SQLite con migraciones y `db/repo.py`. Implementá `inversor actualizar` (ingesta incremental de todo el universo de `config/universo.yaml`) y `calidad/chequeos.py`. Usá como referencia el código de `legado/` pero corregí los errores listados en `01_diagnostico.md` (fechas UTC→Buenos Aires, moneda por especie, no reescribir historia, un fallo de fuente no detiene la corrida). Tests con respuestas grabadas en `tests/fixtures/` (sin red en los tests).

**Aceptación**: `inversor actualizar` carga todas las tablas; una segunda corrida solo agrega fechas nuevas; si se corta la red de una fuente, el resto se carga y queda un aviso; tests de cada cliente y de los chequeos de calidad.

## Etapa 2 · Analítica (3–4 días)

**Prompt**
> Etapa 2 según `03_analitica.md` secciones 1, 2, 3 y 7. Implementá `rendimientos.py`, `renta_fija.py` (convención 30/360 semestral, liquidación T+1 con feriados, cronogramas desde `config/bonos/*.yaml` con fuente), `pesos.py` (tasa real esperada con REM serie 29, breakeven cambiario vs banda serie 1188), `fci.py`, `macro.py` (tablero mensual y anual de Argentina y mundo) y el seguimiento de recomendaciones con cupones. `inversor analizar` guarda todo en `metricas` con una corrida nueva. Para los cronogramas, cargá los del canje 2020 desde el prospecto (URL en `config/bonos/`) y dejá marcados como "a verificar" los de 2038, 2041 y 2046.

**Aceptación**: tests con valores de referencia: TIR y paridad de 3 bonos dentro de ±0,15 pp de lo que publica el broker (yo te paso los valores); tasa real y breakeven con casos calculados a mano; bonos sin cronograma aparecen como "sin analizar".

**Tarea para vos**: anotar TIR y paridad de AL30, GD30 y GD35 desde tu broker el día que corras los tests.

## Etapa 3 · Backtests y cartera (2–3 días)

**Prompt**
> Etapa 3 según `03_analitica.md` secciones 4 y 5. Motor de backtest genérico walk-forward con costos, referencias, ventanas móviles de 36 meses y regla de aprobación. Test que demuestre que la decisión no usa datos futuros. Implementá las 5 estrategias candidatas y `cartera.py` (asignación estratégica desde `config/perfil.yaml`, ajustes tácticos solo de estrategias aprobadas, bandas y límites duros, compras sugeridas para el aporte). `inversor backtest` guarda resultados en `backtests`.

**Aceptación**: la estrategia del prototipo (`momentum_sectores`) reproduce aproximadamente su resultado anterior y queda no aprobada; los límites duros nunca se violan (test con propuestas extremas); compras del aporte suman ≤ aporte.

## Etapa 4 · Proyecciones (1–2 días)

**Prompt**
> Etapa 4 según `03_analitica.md` sección 6. Bootstrap por bloques con semilla fija, escenarios de bonos (TIR de salida, reestructuración con recupero configurable), escenarios de pesos (REM, techo de banda, salto), proyección de cartera con aportes y pruebas de estrés históricas. Guardá percentiles en `proyecciones`.

**Aceptación**: resultados reproducibles con la misma semilla; con volatilidad cero la proyección coincide con el cálculo de interés compuesto; los escenarios de bonos coinciden con flujos calculados a mano para un caso.

## Etapa 5 · Panel web (3–4 días)

**Prompt**
> Etapa 5 según `05_frontend.md`. Construí la app Streamlit con las 11 páginas, Plotly, selectores de moneda y período, y el simulador de proyecciones. Las páginas solo leen de `repo.py`/`analitica/`. Si falta una serie, mostrar "sin datos". `inversor app` la abre. Antes de diseñar los gráficos, usá el skill `dataviz` si está disponible.

**Aceptación**: todas las páginas abren sin errores con la base actual; el simulador responde en menos de 2 segundos; los valores de "Este mes" coinciden con el informe (test).

## Etapa 6 · Agentes (4–5 días)

**Prompt**
> Etapa 6 según `04_agentes.md`. Usá el skill `claude-api` para escribir correctamente las llamadas al SDK de Python (modelo `claude-opus-5-5`, pensamiento adaptativo, `output_config.effort`, salida estructurada, búsqueda web `web_search_20260209` con `allowed_domains`, respaldo `fallbacks`, streaming, caché de prompts, manejo de `stop_reason`). Implementá `herramientas.py` (solo lectura, `strict: true`), `esquemas.py`, los prompts en `prompts/`, `marcadores.py`, `verificador.py` (procedencia de URLs, cifras sueltas, marcadores inválidos) y `orquestador.py` con A1–A4 en paralelo, A5, límites en código, A6 con una sola vuelta, A7 y A8. Guardá todo en `narrativas`, `recomendaciones`, `fuentes_web` y el costo en `corridas`. Incluí un modo `--simulado` que use respuestas grabadas para testear sin gastar.

**Aceptación**: el modo simulado corre de punta a punta en los tests; una corrida real produce un informe sin marcadores inválidos ni URLs no verificadas; el costo queda registrado; un test demuestra que un ajuste fuera de banda se recorta.

## Etapa 7 · Corrida mensual e informes (1–2 días)

**Prompt**
> Etapa 7. Implementá `inversor mensual` que encadena actualizar → calidad → analizar → backtest → proyecciones → agentes → informe (JSON, Markdown y HTML con gráficos estáticos de Plotly) en `informes/AAAA-MM/`. Si falla un chequeo crítico, no generar recomendación y explicar por qué. Agregá instrucciones en `ESTADO.md` para programarlo con el Programador de tareas de Windows (primer día hábil de cada mes) y una actualización diaria opcional de datos.

**Aceptación**: una corrida completa genera los tres archivos y aparece en el panel; repetir la corrida el mismo día crea una corrida nueva sin pisar la anterior.

## Etapa 8 (opcional) · Ejecución con PPI (2–3 días, solo sandbox)

**Prompt**
> Etapa 8, solo entorno de prueba (sandbox) de PPI. Implementá `ejecucion/ppi.py` con la API oficial de PPI: leer cartera y saldos, cotizar y enviar órdenes **limitadas** a partir de las compras aprobadas del mes. Reglas en código: interruptor único sandbox/real (por defecto sandbox), monto máximo por orden y por mes, solo compras de instrumentos del universo, precio límite con tolerancia máxima, confirmación explícita por orden en la terminal o el panel, registro de cada orden y respuesta. Las credenciales se leen de `.env`; nunca se imprimen. No implementes modo real sin que yo lo pida en una sesión aparte.

**Aceptación**: en sandbox, un plan aprobado genera órdenes que se envían solo tras confirmar cada una; intentar superar un límite falla con mensaje claro; test que garantiza que el modo real no se activa por defecto.

---

## Mejoras posteriores (cuando lo anterior esté estable)

- Obligaciones negociables en dólares con cronogramas y TIR.
- Bonos CER, TAMAR, duales y dollar linked con su motor de flujos.
- FRED para inflación y tasas de EE.UU. oficiales (clave gratuita).
- Conjunto de evaluación de informes y ajuste de prompts medido.
- Alertas entre meses (por ejemplo, dólar cerca del techo de la banda, caída fuerte de bonos) por correo o notificación.
- Módulo `mi_cartera`: comparar tus tenencias reales (exportadas del broker) contra la cartera objetivo.
