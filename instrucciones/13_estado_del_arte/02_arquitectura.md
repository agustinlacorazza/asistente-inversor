# 02 · Arquitectura

## 1. Vista general

Inversor 3 es un **monolito modular local**: un solo proceso de Python que contiene el motor, la API y la
ventana. La interfaz es una aplicación web (React) servida por ese mismo proceso y mostrada en una ventana
nativa de Windows (WebView2). No hay servidores remotos propios.

Se entrega como un **programa instalado** (`Inversor.exe`, construido con PyInstaller) con instalador y
actualizaciones automáticas de Velopack. La persona nunca ve una terminal ni un "servidor": la API es interna y
vive y muere con la ventana (`10_escritorio.md` §2).

```mermaid
flowchart LR
    P([Persona]) --> V[Ventana nativa<br/>pywebview + WebView2]
    V -->|HTTP 127.0.0.1<br/>cookie de sesión| API[API local<br/>FastAPI]
    API --> APP[Aplicación<br/>casos de uso + trabajos]
    APP --> DOM[Dominio puro<br/>renta fija, cartera, riesgo,<br/>proyecciones, planes, reglas]
    APP --> PUE{{Puertos<br/>interfaces}}
    PUE --> BD[(SQLite WAL<br/>carpeta de datos)]
    PUE --> FU[Fuentes de mercado<br/>BCRA, ArgentinaDatos, data912,<br/>BYMA, DolarApi, Yahoo]
    PUE --> IA[IA<br/>Claude / OpenAI / Gemini]
    PUE --> SEC[Administrador de<br/>credenciales de Windows]
    PUE --> BRK[Broker PPI<br/>prueba → real]
    PUE --> ARC[Informes<br/>carpeta de datos]
    PUE --> ACT[Actualizaciones<br/>Velopack + canal local]
```

La carpeta de datos es `%APPDATA%\Inversor\` en la versión instalada y `software/datos/` en modo desarrollo
(`10_escritorio.md` §4).

## 2. Capas y reglas de dependencia

| Capa | Paquete | Contiene | Puede importar | NO puede importar |
|---|---|---|---|---|
| Núcleo | `inversor.nucleo` | Fechas, dinero, monedas, procedencia, errores base, formato es-AR | Solo biblioteca estándar y `numpy` | Nada del paquete |
| Configuración | `inversor.config` | Modelos Pydantic y carga de perfil, universo, bonos, planes | `nucleo` | `dominio`, `aplicacion`, `adaptadores`, `api` |
| Dominio | `inversor.dominio` | Cálculo puro: renta fija, pesos, renta variable, cartera, reglas, riesgo, proyecciones, planes, textos del informe | `nucleo`, `config` (solo modelos) | E/S de cualquier tipo: archivos, red, base, reloj del sistema, variables de entorno |
| Aplicación | `inversor.aplicacion` | Casos de uso, orquestación, trabajos, puertos (interfaces `Protocol`) | `nucleo`, `config`, `dominio` | `adaptadores`, `api`, `escritorio` |
| Adaptadores | `inversor.adaptadores` | SQLite, fuentes HTTP, proveedores de IA, secretos, broker, archivos | `nucleo`, `config`, `aplicacion.puertos`, tipos de `dominio` | `api`, `escritorio` |
| API | `inversor.api` | FastAPI: rutas, esquemas, seguridad, eventos | `aplicacion`, `nucleo`, `config` | `adaptadores` (salvo en `api/dependencias.py`, que arma todo) |
| Escritorio | `inversor.escritorio` | Arranque del ejecutable, modo (instalado o desarrollo), ventana, instancia única, lista de saltos, cierre ordenado | `api` (para arrancar), `nucleo` | `dominio`, `adaptadores` |

Estas reglas se hacen cumplir con **import-linter** (contratos en `pyproject.toml`, ver `03_backend.md` §3).
Una violación hace fallar `scripts/verificar.ps1`.

**El dominio es puro.** Recibe datos ya leídos (listas, arreglos de `numpy`, modelos) y devuelve resultados.
No llama a `datetime.now()`: recibe la fecha. No lee configuración del disco: la recibe. Esto es lo que
permite probarlo con propiedades y con el golden master.

## 3. Estructura de carpetas objetivo

```text
D:\trading\
├── AGENTS.md                  # reglas permanentes (fuente única)
├── CLAUDE.md                  # contiene solo: @AGENTS.md
├── GEMINI.md                  # contiene solo: @AGENTS.md
├── ESTADO.md                  # qué está hecho, qué falta, últimas verificaciones
├── README.md                  # qué es y cómo arrancar (corto)
├── NOVEDADES.md               # novedades por versión, para la persona (10 §7.5)
├── pyproject.toml             # dependencias, ruff, mypy, pytest, import-linter
├── uv.lock                    # versiones exactas con hashes (en git)
├── .python-version            # 3.14 (o 3.13, lo decide E0)
├── .config/dotnet-tools.json  # versión fija de vpk (Velopack), igual a la de `velopack` en uv.lock
├── scripts/
│   ├── verificar.ps1          # TODA la verificación (ver 11 §9)
│   ├── construir.ps1          # instala dependencias y construye la interfaz
│   ├── empaquetar.ps1         # interfaz + PyInstaller + autoprueba + Defender, sin publicar (10 §7.6)
│   ├── publicar.ps1           # verifica, empaqueta y publica una versión en el canal (10 §7.6)
│   ├── probar_actualizacion.ps1 # instala, actualiza y desinstala la app de prueba (11 §10)
│   ├── abrir_desarrollo.ps1   # abre la versión del repositorio sin consola (10 §13)
│   ├── terceros.py            # genera TERCEROS.txt con las licencias de las dependencias
│   ├── iconos.py              # genera ICO/PNG desde los SVG maestros
│   └── exportar_openapi.py    # escribe codigo/openapi.json (--verificar: falla si difiere)
├── empaquetado/               # inversor.spec, entrada.py, version_info.plantilla, instalador.png,
│                              # actualizaciones.json (10 §5)
├── publicaciones/             # NO va a git: canal local de actualizaciones (instaladores y paquetes)
├── dist/, build/              # NO van a git: salida de PyInstaller
├── codigo/
│   ├── config/                # perfil.json, universo.json, bonos.json, planes.json, comisiones.json (13 §4),
│   │                          # ia.json (15 §4) (+ esquemas)
│   ├── inversor/
│   │   ├── __init__.py        # __version__
│   │   ├── __main__.py        # CLI
│   │   ├── nucleo/            # fechas.py, dinero.py, procedencia.py, errores.py, formato.py, huella.py,
│   │   │                      # rutas.py (carpetas programa, local, datos y descargas; 10 §4)
│   │   ├── config/            # modelos.py, carga.py, migraciones_config.py
│   │   ├── dominio/
│   │   │   ├── renta_fija/    # flujos.py, rendimiento.py (TIR, duración, convexidad, paridad, spread)
│   │   │   ├── pesos/         # letras.py, caucion.py, plazo_fijo.py, fondos.py
│   │   │   ├── renta_variable/# metricas.py, tendencia.py
│   │   │   ├── mercado/       # tablero.py, situacion.py
│   │   │   ├── reglas/        # estrategias.py, backtest.py, aprobacion.py
│   │   │   ├── cartera/       # asignacion.py, limites.py, compras.py
│   │   │   ├── riesgo/        # escenarios.py, medidas.py (VaR, CVaR)
│   │   │   ├── proyecciones/  # expectativas.py, simulacion.py, bootstrap.py, calibracion.py, estres.py
│   │   │   ├── planes/        # mercado_plan.py, planificador.py, planes.py, validacion.py, seguimiento.py
│   │   │   ├── costos/        # comisiones.py (DesgloseCosto), neto.py, eleccion_broker.py (13 §5)
│   │   │   └── informe/       # textos.py, cambios.py, explicacion.py, riesgos.py
│   │   ├── aplicacion/
│   │   │   ├── puertos.py     # Protocol: Reloj, Repositorios, Fuentes, ProveedorLLM, PasarelaIA (15 §3),
│   │   │   │                  # AlmacenSecretos, Broker, Actualizador
│   │   │   ├── corrida_mensual.py
│   │   │   ├── planes.py      # generar, calcular, guardar, seguir
│   │   │   ├── ia.py          # orquestación de agentes como grafo en paralelo (14 §3); solo usa PasarelaIA
│   │   │   ├── aportes.py, perfil.py, cartera_real.py, ordenes.py
│   │   │   ├── actualizaciones.py # buscar, descargar y aplicar con sus condiciones (10 §7.3)
│   │   │   ├── importacion.py # importar datos de la versión anterior (10 §11.2)
│   │   │   └── trabajos.py    # cola de un trabajador, cancelación, eventos
│   │   ├── adaptadores/
│   │   │   ├── base/          # conexion.py, migraciones.py, repositorios/*.py, respaldos.py  (TODO el SQL)
│   │   │   ├── fuentes/       # http.py, cache.py, bcra.py, argentinadatos.py, data912.py, byma.py,
│   │   │   │                  # dolarapi.py, yahoo.py, ingesta.py, calidad.py
│   │   │   ├── ia/            # proveedores/ (gemini, claude, openai, openrouter, local, simulado) y
│   │   │   │                  # pasarela/ (enrutador, limitador, reintentos, circuito, cache, telemetria): 15 §2
│   │   │   ├── secretos/      # almacen_windows.py, migracion_boveda.py
│   │   │   ├── broker/        # ppi.py, simulado.py
│   │   │   ├── actualizaciones/ # velopack.py (UpdateManager), simulado.py (pruebas)
│   │   │   └── archivos/      # informe_html.py, informe_md.py
│   │   ├── api/
│   │   │   ├── app.py         # crear_app()
│   │   │   ├── dependencias.py# composición: arma adaptadores y casos de uso
│   │   │   ├── seguridad.py   # Host, Origin, sesión, CSRF, CSP, límites de tamaño
│   │   │   ├── errores.py     # problem+json
│   │   │   ├── eventos.py     # SSE
│   │   │   ├── esquemas/      # modelos Pydantic de entrada/salida por recurso
│   │   │   └── rutas/         # salud, sesion, informes, analisis, trabajos, actividad, mercado, planes,
│   │   │                      # aportes, simulaciones, perfil, brokers, comisiones, ia, fuentes, sistema,
│   │   │                      # app, importacion, cartera, ordenes
│   │   └── escritorio/        # principal.py, modo.py, ventana.py, instancia.py, lista_de_saltos.py,
│   │                          # cierre.py, registro.py
│   └── tests/
│       ├── unidad/            # dominio y núcleo
│       ├── propiedades/       # Hypothesis
│       ├── contratos/         # fuentes con respuestas grabadas (sintéticas o anonimizadas)
│       ├── integracion/       # base, casos de uso, API
│       ├── golden/            # pruebas de caracterización + instantáneas JSON
│       ├── seguridad/         # pruebas de los controles de 09
│       └── datos_sinteticos/  # generador de base de prueba
├── interfaz/                  # React + TypeScript (ver 07)
│   ├── package.json, package-lock.json, vite.config.ts, tsconfig.json, eslint.config.js
│   ├── index.html
│   ├── public/iconos/         # SVG maestros y exportados
│   ├── src/
│   └── pruebas/               # Playwright (e2e, accesibilidad, visual)
├── software/
│   ├── Inversor.pyw           # lanzador de DESARROLLO sin consola (10 §13)
│   ├── iconos/                # .ico y .png de la app (en git; los usa el empaquetado)
│   ├── datos/                 # NO va a git: datos del modo desarrollo (base, copias, caché, registro)
│   ├── informes/              # NO va a git (modo desarrollo)
│   └── web/                   # interfaz construida (dist). NO va a git. Se genera con construir.ps1
└── instrucciones/             # documentación y planes
```

Fuera del repositorio, la versión instalada usa `%LOCALAPPDATA%\Inversor\` (programa, lo maneja Velopack) y
`%APPDATA%\Inversor\` (datos de la persona). Ver `10_escritorio.md` §4.

`software/web/` actual (HTML/JS sin construir) se reemplaza por la salida de `interfaz/` en la etapa E10. Hasta
entonces conviven: el servidor sirve la interfaz vieja.

## 4. Mapa de migración (módulo actual → destino)

| Actual (`codigo/inversor/`) | Destino | Notas |
|---|---|---|
| `comun.py` | `nucleo/fechas.py`, `nucleo/formato.py`, `nucleo/huella.py`, `config/carga.py` | Rutas a `nucleo/rutas.py` |
| `perfil.py`, `planes_config.py` | `config/modelos.py`, `config/carga.py` | Validación completa con Pydantic |
| `db.py` | `adaptadores/base/` | Migraciones intactas (1 a 3) + nuevas desde la 4 |
| `fuentes.py`, `ingesta.py` | `adaptadores/fuentes/*` | Un archivo por fuente; `calidad.py` con los chequeos |
| `analitica.py` | `dominio/renta_variable`, `dominio/pesos`, `dominio/mercado` | Separar lectura de base (va a repositorios) de cálculo |
| `renta_fija.py` | `dominio/renta_fija/` | Sin cambios de fórmula |
| `backtest.py` | `dominio/reglas/` | Criterio de aprobación nuevo en E5 |
| `cartera.py` | `dominio/cartera/` | Compras con `Decimal` y lotes |
| `riesgo.py`, `escenarios.py` | `dominio/riesgo/` | |
| `expectativas.py`, `proyecciones.py` | `dominio/proyecciones/` | Vectorizar en E5 |
| `mercado_plan.py`, `planificador.py`, `planes.py`, `validacion.py`, `seguimiento_planes.py` | `dominio/planes/` + `aplicacion/planes.py` | Lo que toca base va a aplicación |
| `gestion_planes.py` | `aplicacion/planes.py` | |
| `informe.py` | `dominio/informe/` + `adaptadores/archivos/` | Texto puro vs escritura de archivos |
| `pipeline.py` | `aplicacion/corrida_mensual.py` | Pasos explícitos con eventos de progreso |
| `agentes.py` | `aplicacion/ia.py` | Flujo de agentes intacto |
| `proveedores.py` | `adaptadores/ia/` | SDKs oficiales y pasarela en E8a (`15`) |
| `secretos.py` | `adaptadores/secretos/` | Almacén de Windows en E8a; migración de `ia.bin` |
| `servidor.py` | `api/` | FastAPI en E6 |
| `escritorio.py`, `vigia.py` | `escritorio/` | `vigia` desaparece en E7a (la ventana es del proceso) |
| `inversor accesos`, `software/Inversor.pyw` | Velopack (E7b) · lanzador de desarrollo | Los accesos los crea el instalador; el `.pyw` queda solo para desarrollo |
| `software/datos/`, `software/informes/` | `%APPDATA%\Inversor\` (instalado) | Se copian en la bienvenida de E7b; el original no se toca |
| `__main__.py` | `__main__.py` | Mismos comandos + nuevos |
| `software/web/motor.js` | — | Se elimina en E10; el cálculo queda solo en Python |
| `software/web/graficos.js` | `interfaz/src/graficos/` | Portado a componentes React |

## 5. Flujos principales

### 5.1 Arranque (doble clic en el icono)

```mermaid
sequenceDiagram
    participant E as Inversor.exe (entrada.py)
    participant V as Velopack
    participant I as escritorio.instancia
    participant S as API (hilo)
    participant W as Ventana
    E->>V: App().run() (atiende instalación, actualización pendiente y desinstalación)
    E->>I: ¿hay otra instancia? (mutex por carpeta de datos + local\instancia.json)
    alt hay una con la misma huella
        I->>S: POST /api/v1/app/mostrar (token de control)
        I-->>E: salir
    else hay una con otra huella
        I->>S: POST /api/v1/app/cierre (espera si hay un trabajo corriendo)
    end
    E->>W: crear la ventana con la pantalla de carga (aparece enseguida)
    E->>S: arrancar en 127.0.0.1:puerto_libre con secreto de arranque
    S-->>W: /salud responde
    W->>S: cargar http://127.0.0.1:puerto/#k=<secreto de un solo uso>
    W->>S: POST /api/v1/sesion {k} → cookie HttpOnly SameSite=Strict
    W->>S: GET /api/v1/informes/ultimo
    Note over S: 10 s después: buscar actualizaciones en segundo plano (5.5)
```

En modo desarrollo, el primer paso lo hace `software/Inversor.pyw` (sincroniza dependencias y construye la
interfaz si cambiaron) y no hay paso de Velopack.

### 5.2 Corrida mensual

```mermaid
sequenceDiagram
    participant UI
    participant API
    participant T as Trabajos
    participant C as corrida_mensual
    UI->>API: POST /api/v1/trabajos {tipo: informe_mensual, descargar, ia, proveedor}
    API->>T: encolar (falla con 409 si hay otro corriendo)
    API-->>UI: 202 {id}
    UI->>API: GET /api/v1/trabajos/{id}/eventos (SSE)
    T->>C: ejecutar(opciones, avisar, cancelado)
    C->>C: respaldo → descarga → calidad → métricas → reglas → cartera → proyección → IA → planes → guardado
    C-->>UI: evento por paso {paso, estado, detalle, avance}
    C-->>UI: evento final {corrida_id, estado: ok|parcial|sin_recomendacion}
```

Los pasos y sus nombres son fijos (la pantalla de progreso los muestra):

| Clave | Texto en pantalla |
|---|---|
| `respaldo` | Copia de seguridad de la base |
| `descarga` | Descargando datos (con avance N de M fuentes) |
| `calidad` | Revisando la calidad de los datos |
| `metricas` | Calculando métricas |
| `reglas` | Probando las reglas contra la historia |
| `cartera` | Armando la cartera del mes |
| `proyeccion` | Proyectando escenarios |
| `ia` | Análisis con IA (solo si se pidió). **Desde E6 sale de esta corrida**: es un trabajo aparte en el carril `ia` (`14` §2), así el informe determinista se ve antes |
| `planes` | Armando los planes a 3 y 6 meses |
| `guardado` | Guardando el informe |

### 5.3 Recalcular un plan (inicio interactivo)

La interfaz manda `POST /api/v1/planes/calculo` con `{paquete_huella, plan, horizonte, monto_ars, tope?, manual?}`.
El servidor tiene el paquete en memoria (cargado por huella), calcula con el mismo código que guarda los planes
y responde en ≤ 50 ms. La interfaz espera 150 ms sin teclear antes de pedir, cancela el pedido anterior
(`AbortController`) y mantiene visible el resultado previo atenuado mientras llega el nuevo. **No hay copia del
motor en JavaScript.**

### 5.4 Clave de IA

`PUT /api/v1/ia/claves/{proveedor}` con `{clave}` → el servidor prueba la clave contra el listado de modelos del
proveedor (sin costo) → si responde bien, la guarda en el Administrador de credenciales de Windows → responde
`{estado}` sin la clave. La interfaz borra el campo. La clave nunca vuelve.

### 5.5 Actualización

```mermaid
sequenceDiagram
    participant P as Persona
    participant W as Interfaz
    participant C as aplicacion.actualizaciones
    participant U as adaptadores.actualizaciones (Velopack)
    participant B as Base
    C->>U: buscar() (al abrir + 10 s, cada 6 h o "Buscar ahora")
    U-->>C: versión 2.9.0 disponible
    C->>U: descargar() (diferencias si hay)
    C-->>W: evento: lista para instalar (aviso con novedades)
    P->>W: "Reiniciar y actualizar" (o "Después": se aplica al cerrar)
    W->>C: POST /api/v1/app/actualizacion/aplicacion
    C->>C: ¿trabajos o confirmaciones de orden en curso? → 409 con el motivo
    C->>B: respaldo "antes-de-actualizar-a-2.9.0" + integridad + punto de control WAL
    C->>U: aplicar y reiniciar (cierre ordenado de la API antes)
    Note over U: Velopack reemplaza la carpeta current y abre la versión nueva
    U-->>C: (versión nueva) migraciones con copia previa, auditoría "app.actualizada", novedades una vez
```

## 6. Decisiones de arquitectura (ADR)

Cada ADR: contexto, decisión, alternativas descartadas, consecuencias. Una decisión nueva o un cambio se
agrega como ADR en `instrucciones/13_estado_del_arte/adr/NNN-titulo.md` y se lista acá.

### ADR-001 · Evolucionar, no reescribir

- **Contexto:** el motor tiene 218 pruebas, fórmulas verificadas y decisiones tomadas con datos reales.
- **Decisión:** migración por etapas ("estrangulador"). Antes de mover código se congelan sus salidas con
  pruebas de caracterización (E1). Cada etapa deja el sistema funcionando.
- **Descartado:** reescritura completa en otro lenguaje (pierde años de trabajo probado y abre errores
  numéricos difíciles de ver).
- **Consecuencia:** convivencia temporal de lo viejo y lo nuevo; la etapa E10 retira la interfaz vieja.

### ADR-002 · Python 3.14 con dependencias controladas (fin de "solo biblioteca estándar")

- **Contexto:** la regla de "solo biblioteca estándar" obligó a escribir a mano un servidor HTTP, clientes de
  IA, la simulación en Python puro y la validación del perfil.
- **Decisión:** Python 3.14 (el que ya usa el `.venv` actual; 3.13 si alguna dependencia de la lista cerrada
  todavía no tiene versión para 3.14, lo verifica E0) gestionado con **uv** (`pyproject.toml` + `uv.lock` con hashes). Lista cerrada de
  dependencias en `03_backend.md` §2. Agregar una exige ADR.
- **Descartado:** Node/TypeScript en el servidor (peor ecosistema numérico y financiero), C#/.NET (reescritura
  total), Rust/Go (exagerado para un análisis mensual).
- **Consecuencia:** hace falta `uv sync` al actualizar; el lanzador lo hace solo (ver `10_escritorio.md` §4).

### ADR-003 · Monolito modular hexagonal con límites verificados

- **Decisión:** capas del §2, puertos como `typing.Protocol` en `aplicacion/puertos.py`, composición en un solo
  lugar (`api/dependencias.py`), contratos de import-linter.
- **Descartado:** microservicios o procesos separados (complejidad sin beneficio para una persona).

### ADR-004 · SQLite en modo WAL, SQL a mano, migraciones propias

- **Decisión:** se mantiene SQLite (`sqlite3` de la biblioteca estándar) y el sistema de migraciones numeradas
  actual. Tablas nuevas con `STRICT`. Disparadores que impiden borrar o modificar registros históricos.
  Repositorios por agregado en `adaptadores/base/repositorios/`.
- **Descartado:** ORM (SQLAlchemy, Alembic): agregan abstracción sin necesidad; Postgres o DuckDB (servidor
  extra o motor analítico innecesario para este volumen).

### ADR-005 · FastAPI con contrato OpenAPI y tipos generados

- **Decisión:** FastAPI + Pydantic v2 + Uvicorn en `127.0.0.1`. El esquema OpenAPI se exporta a
  `codigo/openapi.json` (en git desde E6) y de él se generan los tipos TypeScript (`openapi-typescript`) y el
  cliente (`openapi-fetch`). Una prueba falla si el esquema exportado no coincide con el del código
  (`16` D-04).
- **Descartado:** seguir con `http.server` (sin validación ni contrato); GraphQL (innecesario).

### ADR-006 · Interfaz en React 19 + TypeScript estricto + Vite

- **Decisión:** React 19, TypeScript `strict`, Vite, TanStack Router (rutas tipadas), TanStack Query (estado del
  servidor), Tailwind CSS v4 con tokens propios, componentes accesibles de Radix a través de shadcn/ui (copiados
  al repositorio, no un paquete cerrado), iconos Lucide. Todo se empaqueta localmente: nada de CDN.
- **Descartado:** seguir con JS sin librerías (no escala: 860 líneas de HTML en cadenas), Svelte o Vue
  (excelentes, pero React tiene más componentes accesibles listos y el agente lo domina mejor).

### ADR-007 · Un solo motor de cálculo (Python)

- **Decisión:** se elimina `motor.js`. El recálculo interactivo llama a la API local (≤ 50 ms).
- **Descartado:** mantener dos motores (riesgo de que diverjan), Pyodide/WebAssembly (pesado y frágil).

### ADR-008 · Gráficos propios en SVG sobre d3 (escalas y formas)

- **Decisión:** componentes React que dibujan SVG con `d3-scale`, `d3-shape` y `d3-array`. Siguen las reglas de
  visualización de `08_diseno_visual.md` §8. Los globos de ayuda son componentes React (nunca `innerHTML`).
- **Descartado:** ECharts, Recharts o similares (difíciles de llevar a estas reglas exactas, y algunos usan
  `innerHTML` en los globos, lo que choca con la política de seguridad).

### ADR-009 · Ventana nativa con pywebview (WebView2)

- **Decisión:** `pywebview` con el motor Edge Chromium (WebView2, ya incluido en Windows 11). La ventana
  pertenece al proceso: cerrarla apaga el programa. Identidad propia en la barra de tareas
  (`AppUserModelID`).
- **Descartado:** Edge en modo `--app` (se agrupa como Edge, necesita latidos para saber si sigue abierta);
  Electron (pesado: trae su propio Chromium y Node); Tauri 2 (trae instalador y actualizador propios, pero exige
  Rust y empaquetar Python como proceso auxiliar; Velopack da instalador y actualizaciones sin cambiar de
  lenguaje, ver ADR-017).

### ADR-010 · Secretos en el Administrador de credenciales de Windows; sin preguntas de seguridad

- **Contexto:** la bóveda actual (`ia.bin`) usa DPAPI + PIN de 4 caracteres + 2 preguntas de recuperación. Las
  preguntas de seguridad son una práctica desaconsejada (las respuestas se adivinan o se averiguan), y para una
  clave de API la recuperación real es simple: se genera otra en la consola del proveedor.
- **Decisión:** `keyring` con el almacén de Windows (protegido por DPAPI y por la sesión del usuario). Sin PIN
  para usar la IA. Un **PIN de la aplicación** (mínimo 6 caracteres, `scrypt`, con espera creciente tras
  errores) se exige solo para acciones de alto impacto: enviar órdenes reales y borrar claves del broker.
  Migración automática de `ia.bin` en E8a.
- **Descartado:** mantener la bóveda con preguntas; guardar en archivos cifrados propios.

### ADR-011 · IA con SDKs oficiales y salida estructurada

- **Decisión:** paquetes oficiales `anthropic`, `openai` y `google-genai`. Un adaptador común con el mismo
  contrato que hoy (`conversar(...)`). Salidas con esquema JSON generado desde modelos Pydantic. Tope de gasto
  mensual en dólares que el código hace cumplir.
- **Descartado:** HTTP propio (hoy funciona, pero cada cambio de API es mantenimiento propio).

### ADR-012 · Dinero con `Decimal`, estadística con `float`

- **Decisión:** montos de compras, órdenes, lotes y redondeos con `decimal.Decimal` y tipos `MontoARS` /
  `MontoUSD`. Estadística, simulación y riesgo con `float64` de `numpy`. Conversión entre monedas solo con un
  `TipoDeCambio` explícito (CCL, MEP u oficial) y su procedencia.

### ADR-013 · Trabajos persistentes con un solo trabajador

- **Decisión:** tabla `trabajos`; dos carriles con un hilo trabajador cada uno (`calculo` e `ia`, ver ADR-021);
  cancelación cooperativa por paso; eventos por SSE. Si el programa se cierra a mitad, al volver a abrir el
  trabajo figura como `interrumpido` y se puede reintentar.

### ADR-014 · Procedencia como tipo

- **Decisión:** `Dato[T]` = valor + `Procedencia(fuente, referencia, fecha_dato, obtenido, metodo)`. La API
  devuelve la procedencia junto a cada cifra que se muestra; la interfaz la muestra al pasar el mouse o al
  tocar el ícono de información.

### ADR-015 · Interfaz construida fuera de git; construcción automática solo en desarrollo

- **Decisión:** `interfaz/` se construye a `software/web/`, que no va a git. La versión instalada trae la
  interfaz ya construida dentro del paquete. En modo desarrollo, el lanzador compara la huella de
  `interfaz/src` + `package-lock.json` con la de la última construcción y, si cambió, construye antes de abrir
  (con una ventana de espera). Node LTS hace falta solo para desarrollar y publicar.

### ADR-016 · Calidad automatizada en un solo comando

- **Decisión:** `scripts/verificar.ps1` corre formato, lint, tipos, límites de capas, pruebas de Python, pruebas
  de la interfaz, e2e, accesibilidad y auditoría de dependencias. Ninguna etapa termina sin verde.

### ADR-017 · Instalador y actualizaciones con Velopack

- **Contexto:** la persona quiere un programa que se instale, se actualice solo y se desinstale como cualquier
  aplicación de primera línea, sin terminal ni "servidor" a la vista.
- **Decisión:** Velopack (paquete `velopack` de Python + herramienta `vpk`, misma versión fija). Instalación por
  usuario sin administrador, accesos con `AppUserModelID` propio, entrada en Aplicaciones instaladas,
  actualizaciones por diferencias desde un canal (carpeta local por defecto), novedades por versión.
- **Descartado:** Inno Setup o NSIS + actualizador propio (habría que escribir y mantener la descarga, la
  verificación y el reemplazo de archivos en uso); MSIX (exige un certificado de confianza instalado en la
  máquina incluso para uso personal); instalar encima a mano (no es una actualización automática);
  Briefcase (arma el instalador pero no trae actualizador).
- **Consecuencias:** hace falta el SDK de .NET en la computadora que construye. La vuelta atrás no es
  automática: se corrige publicando una versión nueva y restaurando el respaldo previo si hiciera falta.

### ADR-018 · Ejecutable con PyInstaller en modo carpeta

- **Decisión:** PyInstaller `onedir`, `console=False`, sin UPX, con recurso de versión e ícono. La carpeta es lo
  que Velopack empaqueta y actualiza.
- **Descartado:** `onefile` (más lento y más marcado por antivirus; Velopack pide una carpeta); Nuitka por ahora
  (construcción mucho más lenta y exige compilador de C; queda como plan B si no se cumple el presupuesto de
  arranque o hay falsos positivos persistentes); distribuir Python + `uv` y construir en la máquina de la
  persona (frágil y lento en el primer arranque).

### ADR-019 · Programa y datos en carpetas separadas

- **Decisión:** programa en `%LOCALAPPDATA%\Inversor\` (de Velopack, se reemplaza al actualizar y se borra al
  desinstalar); datos de la persona en `%APPDATA%\Inversor\` (sobreviven a actualizar y a desinstalar); todas
  las rutas salen de `nucleo/rutas.py`; `INVERSOR_DATOS` la reemplaza en pruebas. Protección de esquema: un
  programa más viejo no abre una base más nueva.
- **Descartado:** datos junto al programa (se perderían al desinstalar); `Documentos` (suele sincronizarse con
  OneDrive y dañar SQLite abierto).

### ADR-020 · API interna por HTTP local en lugar de un puente directo

- **Contexto:** la persona no quiere "un servidor". pywebview ofrece un puente directo JavaScript ↔ Python
  (`js_api`) que evitaría el puerto.
- **Decisión:** se mantiene la API HTTP en `127.0.0.1`, **interna e invisible**: hilo del mismo proceso, puerto
  al azar, secreto de sesión, sin consola, termina con la ventana.
- **Motivos:** contrato OpenAPI con tipos generados, pruebas de la API con `httpx`, desarrollo de la interfaz en
  un navegador común con recarga en caliente, pruebas de punta a punta con Playwright, progreso en vivo por SSE.
  Los riesgos del puerto local están cubiertos (`09` T1 a T3) y probados.

### ADR-021 · La IA fuera del camino crítico

- **Contexto:** con IA, la corrida tarda varios minutos y no se sabe si avanza (pedido del 08/12/2026).
- **Decisión:** el informe determinista termina y se muestra primero; el análisis con IA es otro trabajo, en su
  propio carril, como grafo en paralelo, por secciones y con versiones. Los ajustes de la IA quedan como una
  variante que la persona elige. Todo trabajo emite eventos con latidos y un vigilante corta lo colgado
  (`14_informe_ia_y_actividad.md`).
- **Descartado:** mostrar texto de la IA a medio escribir (rompe la verificación de cifras); bajar de modelo para
  ganar tiempo sin evaluarlo.

### ADR-022 · Comisiones por broker con fuente, calculadas por el código

- **Decisión:** catálogo `comisiones.json` con cada valor citado del cuadro tarifario oficial (o `s/d`),
  comisiones propias de la persona de solo agregar, cálculo puro en `dominio/costos` y rendimientos siempre
  rotulados como brutos o netos. La IA recibe costos en porcentajes y los nombres de brokers como marcas
  (`13_brokers_y_comisiones.md`).
- **Descartado:** costo genérico único (el de hoy); leer cuadros tarifarios en forma automática; que la IA
  estime comisiones.

### ADR-023 · Pasarela de modelos propia, sin dependencias nuevas

- **Decisión:** interfaz común `ProveedorLLM` y `PasarelaIA` con enrutamiento por tarea, respaldo, limitador por
  nivel, reintentos con jitter y `Retry-After`, cortacircuito, caché y telemetría (`15_pasarela_ia.md`).
  OpenRouter y los modelos locales se usan con el paquete `openai` y otra dirección base.
- **Descartado:** LiteLLM y pasarelas similares (grandes, cambian todas las semanas, rompen la lista cerrada);
  dejar los reintentos a cada SDK (no conocen la cuota diaria ni el respaldo).
