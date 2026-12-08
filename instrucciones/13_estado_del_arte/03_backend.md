# 03 · Backend (Python)

## 1. Herramientas

| Herramienta | Uso | Regla |
|---|---|---|
| Python 3.14 (o 3.13, ver E0) | Lenguaje | Fijado en `.python-version`; uv lo instala |
| uv | Entorno, dependencias, ejecución | `uv sync --frozen` en verificación; `uv.lock` siempre en git |
| ruff | Formato y lint | `ruff format` + `ruff check` sin errores |
| mypy | Tipos | `--strict` en `nucleo`, `config`, `dominio`, `aplicacion`; normal en el resto |
| import-linter | Límites de capas | Contratos del §3 |
| pytest | Pruebas | Corre también las pruebas `unittest` existentes |
| Hypothesis | Pruebas de propiedades | En `tests/propiedades/` |
| pip-audit | Vulnerabilidades conocidas | Sin hallazgos altos o críticos |

## 2. Dependencias (lista cerrada)

**De ejecución:**

| Paquete | Para qué | Notas |
|---|---|---|
| `fastapi` | API local | |
| `uvicorn` | Servidor ASGI | Sin `[standard]`: no hace falta `uvloop` en Windows |
| `pydantic` (v2) | Modelos, validación, esquemas JSON | |
| `httpx2` (`>=2.12,<3`) | Pedidos a fuentes y verificación de claves | `verify=True` siempre. Único cliente HTTP del proyecto (`16` D-02, `ADR-001`), compartido con `anthropic`, `openai`, `google-genai` y `fastapi` |
| `numpy` | Simulación, riesgo, estadística | |
| `scipy` | `brentq` para TIR, `optimize` si el planificador lo necesita, estadística | |
| `tzdata` | Zona horaria de Buenos Aires en Windows | |
| `keyring` | Administrador de credenciales de Windows | Backend `WinVaultKeyring` |
| `pywebview` | Ventana nativa (WebView2) | Solo escritorio |
| `velopack` | Instalación y actualizaciones (`10` §6 y §7) | Misma versión que `vpk` en `.config/dotnet-tools.json`; solo en `adaptadores/actualizaciones/` y `empaquetado/entrada.py` |
| `anthropic`, `openai`, `google-genai` | IA | Importados de forma perezosa: si falta uno, ese proveedor figura "no instalado" |

**De desarrollo:** `pytest`, `pytest-cov`, `pytest-timeout`, `hypothesis`, `httpx2.MockTransport` (simular `httpx2`, sin `respx`; ver `ADR-001`),
`time-machine` (congelar el reloj), `ruff`, `mypy`, `import-linter`, `pip-audit`. Los íconos se generan con el script actual, que usa Edge sin cabeza (sin dependencias).

**De empaquetado** (grupo `empaquetado` de `uv`, no se instala para usar la app): `pyinstaller`. Fuera de Python:
SDK de .NET 8 o posterior y `vpk` (herramienta local fijada), solo en la computadora que publica.

Cualquier otro paquete exige un ADR aprobado. Prohibidos: `requests` (se usa `httpx2`), `httpx` (duplicado), `respx` (incompatible con `httpx2`), `pandas` (no hace falta
para este volumen; `numpy` alcanza), ORMs, librerías de "trading" que envíen órdenes.

## 3. `pyproject.toml` (fragmentos obligatorios)

```toml
[project]
name = "inversor"
requires-python = ">=3.13"          # la versión exacta, en .python-version
dynamic = ["version"]

[project.scripts]
inversor = "inversor.__main__:main"

[tool.ruff]
line-length = 120
target-version = "py313"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "SIM", "RUF", "S", "PTH", "DTZ", "N", "PL", "PERF"]
# DTZ: prohíbe datetime sin zona; S: reglas de seguridad (bandit)

[tool.mypy]
python_version = "3.13"   # mínimo soportado; se prueba con la de .python-version
strict = true
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
testpaths = ["codigo/tests"]
addopts = "-q --strict-markers --timeout=120 -m \"not red\""   # `pytest -m red` lo reemplaza a mano
markers = ["lento: pruebas de más de 5 s", "golden: caracterización",
           "red: sale a internet; nunca corre en verificar.ps1"]

[tool.importlinter]
root_package = "inversor"

[[tool.importlinter.contracts]]
name = "Capas"
type = "layers"
layers = ["inversor.escritorio", "inversor.api", "inversor.adaptadores", "inversor.aplicacion",
          "inversor.dominio", "inversor.config", "inversor.nucleo"]

[[tool.importlinter.contracts]]
name = "El dominio no hace E/S"
type = "forbidden"
source_modules = ["inversor.dominio", "inversor.nucleo"]
forbidden_modules = ["sqlite3", "httpx", "urllib", "socket", "keyring", "webview", "fastapi", "subprocess",
                     "velopack"]
```

El contrato de capas permite que una capa importe a las de abajo. Además hace falta un tercer contrato
`forbidden`: `inversor.api` no importa `inversor.adaptadores`, con una sola excepción declarada en
`ignore_imports` para `inversor.api.dependencias` (el único lugar donde se arma todo). Y otro igual para
`inversor.escritorio`, que tampoco importa `inversor.dominio` ni `inversor.adaptadores`. Y uno más:
`inversor.dominio` no importa `inversor.config.carga` (solo los modelos; la lectura de archivos es E/S).

## 4. Convenciones de código

- Nombres de dominio en español, sin tildes en identificadores (`duracion`, `aporte_mensual`). Términos técnicos
  universales pueden quedar en inglés si no tienen traducción clara (`hash`, `token`, `etag`).
- Funciones puras siempre que se pueda. Nada de variables globales mutables (hoy existen `PROGRESO` y
  `fuentes.viejos`: desaparecen).
- El reloj se inyecta (`Reloj` en `puertos.py`). Prohibido `datetime.now()` fuera de `adaptadores` y
  `nucleo/fechas.py`.
- Tipos en todas las firmas. `dataclass(frozen=True, slots=True)` para valores del dominio; Pydantic para lo que
  cruza un borde (configuración, API, respuestas de fuentes, salidas de IA).
- Errores: jerarquía propia en `nucleo/errores.py` (`ErrorInversor` → `ErrorDatos`, `ErrorFuente`,
  `ErrorConfiguracion`, `ErrorIA`, `ErrorSecretos`, `ErrorBroker`, `LimiteViolado`, `Conflicto`). Nunca
  `except Exception` salvo en bordes (fuentes, IA, trabajos) y siempre registrando y convirtiendo.
- Docstring de una línea que dice **qué** y, si no es obvio, **por qué**. Las fórmulas citan su origen
  (documento y sección).
- Archivos de ≤ 400 líneas; funciones de ≤ 60 líneas salvo justificación.

## 5. Núcleo (`inversor.nucleo`)

### 5.1 Fechas (`fechas.py`)

```python
ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
def ahora_utc() -> datetime        # solo en adaptadores
def hoy_ba(reloj: Reloj) -> date
def sumar_meses(dia: date, meses: int) -> date   # igual que hoy, con prueba de fin de mes
def dias_habiles(desde: date, hasta: date, feriados: frozenset[date]) -> int
```

### 5.2 Dinero (`dinero.py`)

```python
class Moneda(StrEnum): ARS = "ARS"; USD = "USD"
class Cambio(StrEnum): CCL = "ccl"; MEP = "mep"; OFICIAL = "oficial"

@dataclass(frozen=True, slots=True)
class Monto:
    valor: Decimal
    moneda: Moneda
    def __add__(self, otro: "Monto") -> "Monto": ...   # error si las monedas difieren

@dataclass(frozen=True, slots=True)
class TipoDeCambio:
    clase: Cambio
    ars_por_usd: Decimal
    procedencia: Procedencia
    def a_usd(self, m: Monto) -> Monto: ...
    def a_ars(self, m: Monto) -> Monto: ...
```

Redondeo: `ROUND_HALF_EVEN` para mostrar; `ROUND_DOWN` para cantidades a comprar (nunca comprar de más).

### 5.3 Procedencia (`procedencia.py`)

```python
@dataclass(frozen=True, slots=True)
class Procedencia:
    fuente: str              # "BCRA", "data912", "Yahoo", "Cálculo", "Perfil"
    referencia: str          # URL, serie o fórmula ("05 §3.2")
    fecha_dato: date | None  # a qué día corresponde el valor
    obtenido: datetime | None# cuándo se descargó (UTC)
    metodo: str = "directo"  # "directo" | "calculado" | "copia_local" | "usuario"
    insumos: tuple["Procedencia", ...] = ()   # para valores calculados

@dataclass(frozen=True, slots=True)
class Dato(Generic[T]):
    valor: T | None          # None = s/d
    procedencia: Procedencia
```

### 5.4 Formato (`formato.py`)

Formato argentino para informes de texto: `num(1234.5, 2) == "1.234,50"`, `pct(0.123) == "12,3%"`,
`None → "s/d"`, signo menos tipográfico `−` en informes. La interfaz tiene su propio formateador equivalente
(`07_frontend.md` §7) y una prueba compara ambos sobre la misma tabla de casos.

### 5.5 Huella (`huella.py`)

SHA-256 de un JSON canónico (`sort_keys=True`, `separators=(",", ":")`, floats con `repr`). Se usa para
paquetes de planes, corridas y la versión del código (`huella_codigo()`, que ahora incluye todos los `.py` de
forma recursiva y la huella de la interfaz construida).

## 6. Configuración (`inversor.config`)

- Un modelo Pydantic por archivo: `Perfil`, `Universo`, `CronogramaBonos`, `ConfigPlanes`. `extra="forbid"`
  para detectar claves mal escritas. Campos `_nota` del JSON permitidos y descartados.
- Validación **completa** (hoy faltan `bonos`, `pesos`, `backtest`, `proyecciones`): rangos, sumas (la
  asignación suma 100), coherencia entre secciones (cada vehículo existe en el universo; cada bono tiene
  cronograma).
- Superposición: ejemplo (`codigo/config/*.json`, dentro de la carpeta `programa`) + usuario
  (`*_usuario.json` en la carpeta `datos`; ver `10` §4), misma regla de fusión que hoy (`_superponer`), con
  prueba.
- Errores legibles en español: `"perfil_usuario.json → asignacion: suma 95, tiene que sumar 100."`.
- `version_config` en cada archivo y migraciones de configuración (si en el futuro cambia una clave, el archivo
  del usuario se migra y se guarda una copia del anterior).
- El perfil se puede editar desde la interfaz (`PUT /api/v1/perfil`), que valida, guarda una copia
  `perfil_usuario.AAAAMMDD-HHMMSS.json` y escribe el nuevo de forma atómica.
- Se exporta el esquema JSON de cada modelo a `codigo/config/esquemas/*.schema.json` para que un editor de texto
  ayude al editar a mano.

## 7. Base de datos (`inversor.adaptadores.base`)

### 7.1 Conexión

```python
def abrir(ruta: Path) -> sqlite3.Connection:
    # PRAGMA journal_mode=WAL (con reintento, como hoy); foreign_keys=ON; busy_timeout=30000;
    # synchronous=NORMAL; temp_store=MEMORY. row_factory = sqlite3.Row. Migrar.
```

Una conexión por pedido de la API, una por trabajo y una por hilo de la pasarela de IA (SQLite no comparte
conexiones entre hilos). Transacciones cortas. Las lecturas de la API nunca esperan a una escritura larga
gracias a WAL (`16` D-15).

### 7.2 Migraciones

Se conservan las migraciones 1 a 3 **tal cual**. Las nuevas se numeran en el orden de las etapas que las crean
(cada una con prueba de que migra una base de la versión anterior con datos y no pierde nada):

```sql
-- 4 (E4): caché de fuentes con metadatos, salud de fuentes y feriados
CREATE TABLE respuestas_fuente (clave TEXT PRIMARY KEY, fuente TEXT NOT NULL, url TEXT NOT NULL,
    obtenido TEXT NOT NULL, estado_http INTEGER NOT NULL, etag TEXT, ultima_modificacion TEXT,
    cuerpo BLOB NOT NULL, bytes INTEGER NOT NULL) STRICT;
CREATE TABLE salud_fuentes (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, fuente TEXT NOT NULL,
    ok INTEGER NOT NULL, desde_copia INTEGER NOT NULL, antiguedad_dias REAL, duracion_ms INTEGER,
    detalle TEXT) STRICT;
CREATE TABLE feriados (fecha TEXT PRIMARY KEY, motivo TEXT, fuente TEXT NOT NULL) STRICT;
```

**Migraciones 5 a 11: el DDL cerrado está en `16_auditoria_y_contratos.md` §2.11** (una sola versión, para que
no haya dos). Resumen:

| N.º | Etapa | Qué crea |
|---|---|---|
| 5 | E5 | `pruebas_reglas` (`05` §6.2), con `huella_regla` para contar reglas distintas en Holm |
| 6 | E6 | `trabajos`, `eventos_trabajo`, `comisiones_persona`, `auditoria`, `preferencias`, **`analisis_ia`, `secciones_ia`, `elecciones_variante`** (el análisis sale de la corrida ya en E6) y `contadores_seguridad` |
| 7 | E6 | Disparadores de protección de la historia, con las excepciones que necesita el código actual (`16` D-07 y D-08) |
| 8 | E8a | Columnas de telemetría en `llamadas_ia` (sin contenido), `cuota_ia`, `cache_ia` |
| 9 | E8b | Huellas y reutilización en `analisis_ia`; `resultados_analistas` |
| 10 | E12 | Columnas de importación en `tenencias`; `importaciones_tenencias`, `mapeos_importacion` |
| 11 | E13 | Idempotencia y montos decimales en `ordenes`; `config_ordenes` de solo agregar |

El número se asigna al crearla; nunca se reutiliza ni se edita una migración ya unida a `main`.

Antes de crear un disparador, el agente DEBE revisar qué columnas actualiza hoy el código (por ejemplo
`corridas.json` justo después de insertarla, `corridas.aprobada`, `planes.estado`) y respetar las excepciones
de `16` §2.11. La prueba `test_historia_protegida` intenta borrar y modificar cada tabla histórica y espera el
error.

La caché de archivos `cache/*.json` de la carpeta de datos se migra a `respuestas_fuente` (con `obtenido` = fecha de
modificación del archivo) y la carpeta se deja de usar, sin borrarla.

### 7.3 Repositorios

Un módulo por agregado: `series.py`, `fotos.py`, `corridas.py`, `recomendaciones.py`, `planes.py`, `aportes.py`,
`trabajos.py`, `cache.py`, `salud_fuentes.py`, `auditoria.py`, `preferencias.py`, `ia.py`, `cartera.py`,
`ordenes.py`. Cada uno recibe la conexión y expone funciones con tipos del dominio. Consultas parametrizadas
siempre (prohibido armar SQL con `f-strings` que incluyan valores).

### 7.4 Respaldos

Igual que hoy (`respaldar`, conserva 12), más: copia antes de cada migración; verificación de integridad
(`PRAGMA integrity_check`) de la copia; restauración desde la interfaz (`POST /api/v1/sistema/restauracion`
con confirmación), que primero respalda la base actual.

## 8. Aplicación: casos de uso y trabajos

### 8.1 Puertos (`aplicacion/puertos.py`)

```python
class Reloj(Protocol):
    def ahora(self) -> datetime: ...          # UTC
class Fuentes(Protocol):
    def actualizar(self, avisar: Avisador, cancelado: Callable[[], bool]) -> list[EstadoFuente]: ...
class PasarelaIA(Protocol): ...               # 15 §3. Lo define E6, con un adaptador sobre proveedores.py
                                              # (16 D-21); E8a cambia la implementación, no el puerto
class AlmacenSecretos(Protocol):
    def leer(self, nombre: str) -> str | None: ...
    def guardar(self, nombre: str, valor: str) -> None: ...
    def borrar(self, nombre: str) -> None: ...
    def existe(self, nombre: str) -> bool: ...
class Broker(Protocol): ...                   # ver 09 §8
```

### 8.2 Casos de uso

| Caso de uso | Entrada | Salida |
|---|---|---|
| `generar_informe_mensual` | opciones (descargar, ia, proveedor), avisador, cancelado | `Corrida` |
| `aprobar_corrida` | id | `Corrida` |
| `calcular_plan` | huella del paquete, plan, horizonte, monto, tope?, manual? | `ResultadoPlan` |
| `guardar_plan` | lo mismo + confirmación | `PlanGuardado` |
| `simular` | pesos, aporte, inicial, años, meta, prob. de default | `Proyeccion` |
| `guardar_aporte` | mes, monto | `Aporte` |
| `leer_perfil` / `guardar_perfil` | — / perfil | perfil validado |
| `estado_ia` / `guardar_clave_ia` / `probar_clave_ia` / `borrar_clave_ia` | proveedor, clave | `EstadoIA` (sin claves) |
| `analizar_con_ia` (E8b) | corrida, proveedor?, reutilizar_analistas | versión de `analisis_ia` (`14` §2) |
| `costos_de_compras` / `calcular_costo` (E5b) | compras o monto, clase, brokers | `DesgloseCosto` (`13` §5) |
| `diagnostico` | — | versión, huella, base, fuentes, tiempos, espacio |
| `cargar_tenencias` (E12) | archivo o filas | `Cartera` |
| `preparar_orden` / `confirmar_orden` (E13) | ver 09 §8 | `Orden` |

`pipeline.mensual` se convierte en `generar_informe_mensual`, con los pasos de `02_arquitectura.md` §5.2 como
funciones separadas y probadas una por una.

### 8.3 Trabajos (`aplicacion/trabajos.py`)

- **Dos carriles** (`14` §2): `calculo` e `ia`, cada uno con su `ThreadPoolExecutor(max_workers=1)`. Un trabajo
  a la vez por carril; un segundo pedido al mismo carril recibe `409 Conflict` con el id del que está corriendo.
  El trabajo de análisis con IA puede ir encadenado al de cálculo (`padre_id`) y usa adentro su propio grupo de
  hilos para las tareas en paralelo (`14` §3.2).
- `avisar(tipo, paso, estado, detalle=None, avance=None, datos=None)` guarda un evento de los tipos de `14` §4.1 y
  lo publica a los suscriptores SSE. Un hilo emite `latido` cada 2 s si el paso no emitió nada, y el vigilante de
  `14` §4.2 controla tiempos esperados, máximos y cuelgues.
- `cancelado()` se consulta entre pasos y dentro de la descarga entre fuentes. Cancelar no deja la base a
  medias: cada paso que escribe lo hace en una transacción.
- Al arrancar, todo trabajo en `corriendo` pasa a `interrumpido`.
- Los eventos se conservan (sirven de registro de tiempos; reemplazan a la tabla `tiempos` para lo nuevo).

## 9. API (`inversor.api`)

### 9.1 Reglas generales

- Prefijo `/api/v1`. JSON en UTF-8. Nombres de campos en `snake_case` español.
- Fechas `AAAA-MM-DD`; momentos ISO 8601 con zona (`2026-12-08T14:02:11Z`).
- Montos como **cadenas decimales** (`"150000.00"`) con su moneda; porcentajes como número en tanto por uno.
- Toda cifra que la interfaz muestre como dato de mercado viaja como `{valor, procedencia}`.
- Errores con `application/problem+json` (RFC 9457):
  `{type, title, status, detail, codigo, campos?: {campo: mensaje}}`. `title` y `detail` en español, para
  mostrar tal cual. Nunca trazas de Python hacia la interfaz (van al registro).
- Paginación por cursor donde haya listas largas (`historial`, `auditoria`).
- Tamaño máximo de cuerpo: 100 KB (1 MB para importar tenencias).

### 9.2 Rutas

| Método y ruta | Qué hace | Respuestas |
|---|---|---|
| `GET /api/v1/salud` | `{app, version, huella, modo}` (sin sesión; lo usa la segunda instancia) | 200 |
| `POST /api/v1/sesion` | Canjea el secreto de arranque por la cookie de sesión | 204, 403 |
| `GET /api/v1/informes/ultimo` | Última corrida completa para el panel | 200, 404 |
| `GET /api/v1/informes` | Historial resumido | 200 |
| `GET /api/v1/informes/{id}` | Una corrida | 200, 404 |
| `POST /api/v1/informes/{id}/aprobacion` | Marca la corrida como aprobada | 200, 404, 409 |
| `GET /api/v1/informes/{id}/archivo.{html,md}` | Informe descargable | 200, 404 |
| `POST /api/v1/trabajos` | `{tipo: "informe_mensual"|"planes", opciones}` | 202, 409, 422 |
| `GET /api/v1/trabajos/{id}` | Estado y eventos | 200, 404 |
| `GET /api/v1/trabajos/{id}/eventos` | Flujo SSE de eventos | 200 (`text/event-stream`) |
| `POST /api/v1/trabajos/{id}/cancelacion` | Pide cancelar | 202, 404, 409 |
| `GET /api/v1/mercado/series/{serie}` | Serie con procedencia (`?desde=`) | 200, 404 |
| `GET /api/v1/planes/paquete` | Paquete vigente (`?corrida=`), con `ETag` | 200, 304, 404 |
| `POST /api/v1/planes/calculo` | Cálculo sin guardar | 200, 409 (paquete viejo), 422 |
| `POST /api/v1/planes` | Guarda un plan | 201, 422 (con `infracciones`) |
| `GET /api/v1/planes`, `GET /api/v1/planes/{id}` | Planes guardados y su seguimiento | 200, 404 |
| `GET /api/v1/aportes/{mes}` · `PUT /api/v1/aportes/{mes}` | Aporte del mes | 200, 422 |
| `POST /api/v1/simulaciones` | Proyección a medida | 200, 409 (sin informe), 422 |
| `GET /api/v1/perfil` · `PUT /api/v1/perfil` | Perfil efectivo / guardar perfil del usuario | 200, 422 |
| `GET /api/v1/ia` | Proveedores, modelo, si hay clave y de dónde, gasto del mes | 200 |
| `PUT /api/v1/ia/claves/{proveedor}` | Prueba y guarda una clave | 200, 400, 422 |
| `POST /api/v1/ia/claves/{proveedor}/prueba` | Prueba la clave guardada | 200, 400 |
| `DELETE /api/v1/ia/claves/{proveedor}` | Borra la clave | 204 |
| `GET /api/v1/fuentes` | Salud y antigüedad de cada fuente | 200 |
| `GET /api/v1/sistema/diagnostico` | Diagnóstico sin datos personales ni secretos | 200 |
| `POST /api/v1/sistema/respaldo` · `POST /api/v1/sistema/restauracion` | Respaldo / restauración | 201, 409 |
| `GET /api/v1/preferencias` · `PUT /api/v1/preferencias/{clave}` | Tema, densidad, etc. | 200, 422 |
| `POST /api/v1/app/mostrar` · `POST /api/v1/app/cierre` | Control entre instancias (token de control) | 204, 403, 409 |
| `POST /api/v1/app/abrir-descargas` · `POST /api/v1/app/abrir-datos` | Abre la carpeta fija de descargas o de datos (`10` §14) | 204 |
| `GET /api/v1/app/actualizacion` | `{modo, version, canal, origen, automatica, ultima_busqueda, disponible?, notas?, estado}` (`10` §7) | 200 |
| `POST /api/v1/app/actualizacion/busqueda` | Busca ahora, en un hilo propio (fuera de la cola de trabajos, para no demorar un informe); la interfaz consulta el estado | 202, 409 (modo desarrollo) |
| `POST /api/v1/app/actualizacion/aplicacion` | `{momento: "ahora"\|"al_cerrar"}`; respalda y aplica | 202, 409 (trabajo u orden en curso, con el motivo) |
| `GET /api/v1/importacion/origen` · `POST /api/v1/importacion` | Detecta datos de la versión anterior / los copia (`10` §11.2) | 200, 201, 409, 422 |
| `POST /api/v1/sistema/borrado-total` | Borra datos y claves (`{confirmacion: "BORRAR"}`), con respaldo previo ofrecido | 202, 422 |
| `POST /api/v1/csp` | Registra violaciones de la política de contenido (`09` §5) | 204 |
| E12: `/api/v1/cartera/...` · E13: `/api/v1/ordenes/...` | Ver `05` §9 y `09` §8 | |
| Brokers y comisiones: `/api/v1/brokers`, `/api/v1/comisiones/...`, `/api/v1/costos/calculo` | Ver `13` §9 | |
| Actividad y análisis con IA: `/api/v1/actividad`, `/api/v1/informes/{id}/analisis/...`, `/api/v1/informes/{id}/variante` | Ver `14` §8 | |
| Pasarela de IA: `/api/v1/ia/proveedores/...`, `/api/v1/ia/rutas`, `/api/v1/ia/telemetria` | Ver `15` §14, tarea 24 | |
| Bóveda vieja: `/api/v1/ia/boveda-vieja/preguntas`, `/migracion`, `/borrado` (E8a) | Ver `16` §2.7 y S-04 | |
| PIN: `/api/v1/seguridad/pin`, `/api/v1/seguridad/pin/olvido` (E8a) | Ver `16` §2.9 | |

**Cuerpos y respuestas de todas las rutas, y el catálogo de códigos de error: `16` §2.** Ninguna ruta recibe un
secreto por la consulta o la ruta.

### 9.3 Eventos en vivo (SSE)

`StreamingResponse` con `media_type="text/event-stream"`. Formato:

```text
event: paso
id: 12
data: {"paso":"descarga","estado":"corriendo","detalle":"BCRA reservas","avance":0.4}

event: fin
id: 31
data: {"estado":"terminado","corrida_id":57}
```

Soporta `Last-Event-ID` para reanudar sin perder eventos. Comentario de mantenimiento `: ping` cada 15 s. Los
eventos `latido` e `ia_avance` son transitorios: viajan sin `id:` y no se guardan. Modelos de cada tipo de
evento: `16` §2.3.

### 9.4 Archivos estáticos

La API sirve `software/web/` (la interfaz construida) con: `index.html` sin caché; archivos con huella en el
nombre (`assets/*-[hash].js`) con `Cache-Control: max-age=31536000, immutable`; cualquier ruta que no sea
`/api/*` ni un archivo existente devuelve `index.html` (rutas de la aplicación). Cabeceras de seguridad en
`09_seguridad.md` §5.

## 10. Registro (log)

- `logging` con formato JSON por línea en `registro/inversor.log` dentro de la carpeta `datos` (`10` §4),
  rotación 5 × 2 MB.
- Campos: `momento`, `nivel`, `modulo`, `mensaje`, `trabajo_id?`, `paso?`, `duracion_ms?`.
- Filtro de redacción obligatorio en el manejador raíz (ver `09_seguridad.md` §9): reemplaza claves de API,
  tokens, cookies y cabeceras `Authorization` por `[oculto]`. Prueba que lo verifica con claves de ejemplo de
  cada proveedor.
- Nunca se registran cuerpos de pedidos de `/ia/claves`, `/perfil` ni `/ordenes`.
- Niveles: `INFO` para pasos, `WARNING` para fuentes caídas y datos viejos, `ERROR` para fallos con traza.

## 11. Línea de comandos

```text
inversor app                         # abre la aplicación (lo mismo que el icono)
inversor mensual [--sin-bajar] [--ia claude|openai|gemini|openrouter|local]
inversor actualizar                  # solo descarga datos
inversor backtest                    # corre y muestra la prueba de reglas
inversor planes [--validar]
inversor verificar-base              # integridad, migraciones, tamaño
inversor exportar-openapi RUTA
inversor diagnostico                 # imprime el diagnóstico (sin secretos)
```

Errores de configuración se muestran como mensaje legible y código de salida 2, sin traza (hoy se ve la traza).

La línea de comandos es una herramienta de desarrollo (`uv run inversor …`). La versión instalada no la expone:
`Inversor.exe` solo acepta `--generar` y `--autoprueba` (`10` §5).
