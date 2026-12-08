# 16 · Auditoría previa a la construcción: decisiones, contratos, blindajes, orden y verificación

Auditoría del 08/12/2026, antes de pasarle la construcción a un agente ejecutor. Se revisaron los documentos
`00` a `15`, `CLAUDE.md`, `ESTADO.md` y el código que hoy toca lo que va a cambiar (`db.py`, `pipeline.py`,
`secretos.py`, `proveedores.py`, `servidor.py`, `agentes.py`). Estado del entorno verificado ese día:

| Qué | Encontrado |
|---|---|
| Python del `.venv` | 3.14.6 |
| `uv` | **No está instalado** |
| SDK de .NET | **No está** (solo el runtime 8.0.21) |
| Node | 24.18.0 (con `npm`) |
| Paquetes del `.venv` | `anthropic` 2.18.0, `pydantic` 2.14.4, **`httpx2` 2.18.1 y `httpcore2`** (no `httpx`) |
| Pruebas actuales | 218, todas pasan, en 87 s (`python -m unittest discover -s tests -t .` desde `codigo/`) |

**Precedencia.** Este documento es el más nuevo del protocolo. Lo que decide acá ya se corrigió también en el
documento de origen; si quedara alguna contradicción, **manda este documento** y el agente la informa.

---

## 1. Decisiones cerradas (puntos que se podían implementar de dos formas)

Formato: qué estaba abierto → qué se decide. La columna "Aplica" dice dónde quedó escrito y en qué etapa se hace.

### 1.1 Entorno y herramientas

| # | Abierto | Decisión | Aplica |
|---|---|---|---|
| D-01 | E0 da por hecho `uv`, que no está instalado. ¿Lo instala el agente? | Lo instala **la persona** antes de E0 (`winget install --id astral-sh.uv -e`, o el instalador de la página oficial de uv). El agente no instala herramientas del sistema. E0 empieza con `uv --version` y para si falla. | `12` E0 |
| D-02 | La lista cerrada dice `httpx` y `respx`, pero el SDK de Anthropic instalado trae `httpx2`. ¿Dos clientes HTTP? | **Un solo cliente HTTP**: el mismo paquete que usan los SDK oficiales en las versiones fijadas. E0 lo verifica en PyPI (`anthropic`, `openai`, `google-genai`) y escribe un ADR corto. Si `respx` no soporta ese paquete, las pruebas usan el transporte simulado del propio cliente y `respx` sale de la lista; si no existe ninguno de los dos, parar y preguntar. | `03` §2, `12` E0 |
| D-03 | Riesgos de compatibilidad (pythonnet, pywebview, PyInstaller con Python 3.14) aparecen recién en E7. | E0 suma una **prueba de humo de factibilidad** en una carpeta temporal, sin código de producción: abrir una ventana de `pywebview` con el Python elegido; guardar, leer y borrar con `keyring` una credencial `InversorPrueba/humo`; empaquetar con PyInstaller un "hola" que importe `numpy`, `scipy`, `keyring` y `webview`, y abrirlo. Si algo falla con 3.14, se elige 3.13 en E0 y no en E7. | `12` E0 |
| D-04 | ¿Dónde vive `openapi.json` antes de que exista `interfaz/`? | `codigo/openapi.json`, en git, desde E6. `scripts/exportar_openapi.py --verificar` falla si difiere del código. E9 genera los tipos TypeScript desde ese archivo. | `03` §9, `07` |
| D-05 | Ejecución de `scripts\*.ps1` con la directiva de ejecución de Windows PowerShell 5.1. | Siempre `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\<nombre>.ps1`. Nunca se cambia la directiva de la máquina. | `11` §9, §5 de este documento |

### 1.2 Datos y persistencia

| # | Abierto | Decisión | Aplica |
|---|---|---|---|
| D-06 | E6 saca la IA de la corrida, pero las tablas del análisis (`analisis_ia`, `secciones_ia`) estaban en la migración 9 (E8b). Y la corrida no se puede modificar (disparadores de la migración 7). ¿Dónde guarda E6 el análisis? | Las tablas `analisis_ia`, `secciones_ia` y `elecciones_variante` se crean en la **migración 6 (E6)**. La migración 9 (E8b) solo agrega huellas y reutilización de analistas. DDL en §2.11. | `03` §7.2, `14` §9 |
| D-07 | El disparador "una corrida no se modifica" rompe `db.guardar_corrida`, que inserta `'{}'` y después actualiza el JSON con el id. | El disparador actúa solo `WHEN OLD.json <> '{}'`. Así el código actual sigue igual y el golden no cambia. | §2.11 (migración 7) |
| D-08 | `aprobar()` pisa la fecha de aprobación si se aprueba dos veces. | `aprobada` se escribe una sola vez (disparador `WHEN OLD.aprobada IS NOT NULL`); la API responde `409 ya_aprobada`. Qué variante eligió la persona va a `elecciones_variante`, de solo agregar; vale la última. | §2.11, `14` §8 |
| D-09 | `llamadas_ia.respuesta` guarda hoy el contenido de la IA; `15` §9.1 dice que la telemetría no lleva contenido. | Desde la migración 8, las filas nuevas dejan `respuesta` en `NULL` y `rol` = tarea. El contenido validado va solo a `secciones_ia`. Las filas viejas no se tocan. | §2.11 (migración 8) |
| D-10 | ¿Se guardan los `latido` (cada 2 s) y los `ia_avance` (cada 1 s)? `03` §9.3 además nombraba "latido" a un comentario SSE cada 15 s. | `latido` e `ia_avance` son **transitorios**: solo viajan por SSE, sin `id:` y sin fila en la base. Los demás tipos se guardan. El comentario SSE de mantenimiento se llama `: ping` (cada 15 s). | §2.3, `03` §9.3, `14` §4.1 |
| D-11 | `eventos_trabajo` "se guardan los de las últimas 50 corridas", pero la regla dice que nunca se borra la historia. | `eventos_trabajo` es un **registro operativo**, no historia: al arrancar se borran los eventos de los trabajos que quedaron fuera de los últimos 50 de cada tipo. La fila de `trabajos` nunca se borra. | `14` §4.1, `01` §4.2 |
| D-12 | Unidades: la corrida guardada usa `peso` de 0 a 100; `03` §9.1 pide tanto por uno. | La corrida guardada **no cambia** (golden). `api/esquemas/` convierte: en `/api/v1` todo porcentaje es tanto por uno (`0.123`) y todo monto es cadena decimal (`"150000.00"`). Las rutas de compatibilidad devuelven la forma vieja. | §2.1 |
| D-13 | Porcentajes de comisiones: `iva_pct: 21` sugiere "por ciento", pero `comision_pct` no lo dice. | En `comisiones.json`, `comisiones_persona` y el perfil, todo `*_pct` está **en por ciento** (`0.5` = 0,5 %; `21` = 21 %), como cadena decimal. En la API v1, tanto por uno. | `13` §4.2 |
| D-14 | Comisiones propias antes de E6 viven en `perfil_usuario.json`. ¿Qué pasa al migrar? | E6 copia el perfil (`perfil_usuario.AAAAMMDD-HHMMSS.json`), pasa las filas a `comisiones_persona`, las saca del perfil y sube `version_config`. | `13` §4.4 |
| D-15 | Conexiones SQLite con varios hilos escribiendo (carril de cálculo, carril de IA, telemetría de la pasarela, API). | Una conexión por pedido, por trabajo **y por hilo de la pasarela**; transacciones cortas; `busy_timeout=30000`. La cuota diaria se actualiza con `INSERT … ON CONFLICT DO UPDATE SET pedidos = pedidos + 1` en una sola sentencia. | `03` §7.1, `15` §6 |
| D-16 | `GET /api/v1/informes/{id}` no tenía esquema; la corrida tiene decenas de bloques. | El contrato `InformeAPI` se **deriva del golden**: un modelo Pydantic por bloque de primer nivel de la corrida (lista en §2.4), con los campos que tiene la instantánea del golden y las conversiones de D-12. Se quita `archivos` (son rutas locales con el usuario de Windows) y `ia` (pasa al análisis). El golden de `/api/v1/informes/ultimo` lo congela. | §2.4 |

### 1.3 Trabajos e IA

| # | Abierto | Decisión | Aplica |
|---|---|---|---|
| D-17 | Tipos de trabajo: `03` dice `"informe_mensual" \| "planes"`; `14` agrega `analisis_ia`. Sin reglas de conflicto. | Enumeración cerrada en §2.3. Pedir un informe con IA cuando el carril `ia` está ocupado → `409 carril_ocupado` y **no se crea nada**. Si el trabajo padre falla o se cancela, el de IA queda `cancelado` con motivo `padre_fallido`. | §2.3 |
| D-18 | Secciones de IA sin lista cerrada ("4 de 6" en un boceto, redactor en cuatro partes, sección de costos en `13` §7). | Siete secciones fijas (§2.5) con el origen de cada campo en el flujo de hoy y en E8b. El contador de la interfaz cuenta 7. | §2.5 |
| D-19 | Reintentar una sección "dentro de una versión", pero las versiones no se modifican una vez terminadas. | Cada intento es una fila nueva en `secciones_ia` (`intento` = n+1). La sección visible es el último intento `lista`; si no hay, el último. La versión pasa de `parcial` a `completo` cuando todas sus secciones tienen un intento `lista`. | §2.5, §2.11 |
| D-20 | ¿Qué contiene la "variante con ajustes de la IA"? Hoy los ajustes cambian también la proyección y los planes. | La variante guarda cartera, compras, recortes y diferencias en pp, más un resumen de proyección recalculado por código con la misma semilla. **Los planes a 3 y 6 meses no se recalculan**: salen siempre de la cartera por reglas, y la pantalla lo dice. | §2.5, `14` §2 |
| D-21 | E6 mueve la IA con el `proveedores.py` actual y E8a cambia todo por la pasarela: refactor doble de los casos de uso. | **E6 ya define el puerto `PasarelaIA`** (`15` §3) e implementa un adaptador `PasarelaLegada` que envuelve `proveedores.py` (solo `generar`, sin limitador). Los casos de uso hablan solo con el puerto desde E6. E8a cambia la implementación sin tocar `aplicacion/ia.py`. | `03` §8.1, `12` E6 |
| D-22 | ¿Cuándo `generar` y cuándo `transmitir`? | Toda tarea usa `transmitir` si el modelo tiene `capacidades.transmision`; si no, `generar`. Así hay `ia_avance` y tiempo al primer fragmento en todas. | `15` §3 |
| D-23 | `PedidoLLM` no tiene cómo decir a qué sección pertenece (caché, telemetría). | Campo `etiqueta: SeccionIA \| None`, que entra en la clave de caché y en `llamadas_ia.seccion`. | `15` §3 |
| D-24 | `max_tokens_salida` por tarea sin valores. Con razonamiento, el pensamiento cuenta dentro del máximo. | Iguales a hoy para no bajar calidad: **16.000** en analistas, estratega, revisor, redacción, verificador y explicar planes; 2.000 en reparar salida; 300 en resumen corto; 1 en la prueba de generación. Bajarlos es una medida del `14` §5.3 (solo con evaluación). | `15` §3, `14` §5.1 |
| D-25 | Un modelo pago sin precio con fuente: el tope mensual no se puede controlar. | Ese destino **no se usa** (filtro 6 de `15` §5) y su estado es `sin_precio` ("Falta el precio del modelo: no se puede controlar el tope"). Gratuito y local cuestan 0. | `15` §5, §9.2 |
| D-26 | `reinicio_diario` era un texto libre ("America/Los_Angeles 00:00"). | Modelo `ReinicioDiario {zona: str (IANA), hora: "HH:MM"}` o `None` (24 h desde el primer pedido). | `15` §4 |
| D-27 | `RespuestaLLM` con `datos` y `texto` a la vez. | Con `esquema`: `datos` no nulo y `texto` nulo. Sin esquema: al revés. Otra combinación es `SALIDA_INVALIDA`. | `15` §3 |
| D-28 | Respaldo del lado del servidor de Anthropic (`BETA_RESPALDO`, hoy activo) contra el respaldo de la pasarela. | **Apagado** desde E8a: el respaldo es uno solo (la pasarela) y la telemetría registra el modelo exacto. | `15` §14 tarea 19 |
| D-29 | Huella de cuota de Claude con sesión de `ant` (no hay clave). | `clave_huella = "sesion_ant"`. Las claves de variables de entorno se resumen igual que las guardadas (`sha256[:12]`). | `15` §6.1 |
| D-30 | Gemini con búsqueda exige mostrar "sugerencias de búsqueda" y la CSP no permite marcos. | Por defecto, **Gemini sin búsqueda** (sus analistas trabajan sin noticias y la sección lo dice) hasta que la persona apruebe una forma de cumplir los términos (ADR). | `06` §7 |
| D-31 | El golden no tiene ninguna corrida con IA, pero E6 y E8b autorizan cambios "en las corridas con IA simulada". | E1 congela un **grupo 8**: `mensual(actualizar=False, ia=True)` con el cliente simulado determinista de las pruebas actuales. | `11` §4, `12` E1 |
| D-32 | `05` §7.3 dice "sin costos propuestos" y E5b reemplaza el costo genérico. | Sin contradicción: `planes.json → costos_ida_y_vuelta_pct` sigue en `null` (nadie inventa costos); desde E5b el costo sale del catálogo con fuente del broker principal, y sin brokers elegidos se usa el genérico actual con su aviso. | `05` §7.3 |

### 1.4 Comisiones

| # | Abierto | Decisión | Aplica |
|---|---|---|---|
| D-33 | "IVA sobre derechos si el cuadro lo dice": no había campo. | `mercado.iva_sobre_derechos: bool \| null` (`null` = incierto, se calcula el caso más caro). | `13` §4.2 |
| D-34 | Comisión distinta para la venta. | Campo opcional `comision_pct_venta` por clase (`null` = igual a la compra). | `13` §4.2 |
| D-35 | Mínimos en pesos y operaciones en dólares. | Las compras del sistema se pagan en pesos (como hoy). Si una operación está en dólares, el monto se pasa a pesos con el MEP de la corrida, con su procedencia; sin MEP, costo `s/d`. | `13` §5.1 |

### 1.5 Escritorio, sesión y API

| # | Abierto | Decisión | Aplica |
|---|---|---|---|
| D-36 | La cookie `inversor_sesion` es la misma para cualquier puerto de `127.0.0.1` (las cookies no se separan por puerto): dos instancias en un mismo navegador se pisan la sesión. | Nombre `inversor_sesion_<puerto>`. El filtro de redacción la reconoce con ese sufijo. | `09` §5 y §9 |
| D-37 | Las rutas de compatibilidad de E6 dejaban `/api/sesion` "como hoy", que entrega el token a cualquiera que llame con la cabecera `Host` correcta (ver S-01). | Desde E6, **toda ruta vieja exige la cookie nueva**. La interfaz vieja suma (E6) un bloque mínimo que lee `#k=`, hace `POST /api/v1/sesion` y borra el fragmento, antes de cualquier otro pedido. | `12` E6, `09` T3 |
| D-38 | `keyring` en un ejecutable de PyInstaller puede no encontrar su backend por los "entry points" y caer en otro. | El backend se crea explícito (`keyring.set_keyring(WinVaultKeyring())`); si la clase activa no es esa, la app se niega a guardar secretos (nunca cae en un backend de texto plano). `--autoprueba` lo verifica. | `09` §7.1, `10` §5 |
| D-39 | Estados de la actualización sin lista cerrada. | Enumeración en §2.8. | `10` §7 |

---

## 2. Contratos cerrados

### 2.1 Convenciones comunes

```python
class Modelo(BaseModel):                       # base de todo lo que cruza la API
    model_config = ConfigDict(extra="forbid", frozen=True)

Momento = Annotated[datetime, ...]             # UTC; se serializa "2026-12-08T14:02:11Z"
DecimalTexto = Annotated[Decimal, PlainSerializer(str, return_type=str)]   # "150000.00"
Fraccion = Annotated[float, Field(ge=-1e6, le=1e6)]                        # tanto por uno: 0.123 = 12,3 %
BrokerId = Literal["balanz", "cocos", "iol", "bull", "ppi", "ieb", "otro"]
ProveedorId = Literal["gemini", "claude", "openai", "openrouter", "local"]

class ProcedenciaAPI(Modelo):
    fuente: str
    referencia: str
    fecha_dato: date | None
    obtenido: Momento | None
    metodo: Literal["directo", "calculado", "copia_local", "usuario"]
    insumos: list["ProcedenciaAPI"] = []

class Cifra(Modelo, Generic[T]):
    valor: T | None                            # None = s/d (la interfaz muestra "s/d")
    procedencia: ProcedenciaAPI
```

Ningún secreto entra por un parámetro de consulta ni por la ruta: solo en el cuerpo, como `SecretStr` (prueba
que recorre el OpenAPI y falla si un parámetro de consulta o de ruta se llama `clave`, `pin`, `token` o
`secreto`).

### 2.2 Errores (`application/problem+json`)

```python
class Problema(Modelo):
    type: str                       # "urn:inversor:problema:<codigo>"
    title: str                      # en español, para mostrar tal cual
    status: int
    detail: str
    codigo: CodigoError
    campos: dict[str, str] | None = None     # con 422
    reintentar_en_s: int | None = None       # con 429; también va la cabecera Retry-After
    trabajo_id: str | None = None            # con carril_ocupado
```

| `codigo` | HTTP | Cuándo |
|---|---|---|
| `sesion_requerida` | 401 | Sin cookie válida |
| `host_invalido` | 403 | `Host` distinto de `127.0.0.1:<puerto>` |
| `origen_invalido` | 403 | `Origin` ajeno, `Sec-Fetch-Site` cruzado o falta `X-Inversor` en un pedido que no es `GET` |
| `token_control_invalido` | 403 | `/app/mostrar` o `/app/cierre` sin el token de `instancia.json` |
| `cuerpo_demasiado_grande` | 413 | Más de 100 KB (1 MB al importar tenencias) |
| `validacion` | 422 | El cuerpo no valida; `campos` dice qué y cómo corregirlo |
| `confirmacion_requerida` | 422 | Falta escribir `BORRAR` u otra confirmación |
| `no_encontrado` | 404 | Corrida, plan, trabajo, versión u orden inexistente |
| `carril_ocupado` | 409 | Ya hay un trabajo en ese carril (`trabajo_id`) |
| `paquete_viejo` | 409 | La huella del paquete de planes ya no es la vigente |
| `sin_informe` | 409 | Simular o planear sin ninguna corrida |
| `ya_aprobada` | 409 | La corrida ya estaba aprobada |
| `estado_invalido` | 409 | Transición no permitida (trabajo, análisis, orden) |
| `modo_desarrollo` | 409 | Actualizaciones pedidas en modo desarrollo |
| `operacion_en_curso` | 409 | Aplicar una actualización con un trabajo o una orden en curso |
| `ia_desactivada` | 409 | Tope mensual en 0 o ningún proveedor activo |
| `proveedor_no_instalado` | 409 | Falta el paquete del SDK |
| `clave_rechazada` | 400 | La prueba de clave recibió 401/403 del proveedor |
| `proveedor_no_disponible` | 502 | La prueba de conexión no pudo llegar al proveedor |
| `demasiados_intentos` | 429 | Prueba de conexión antes de 10 s, PIN o migración bloqueados, más de 5 conexiones SSE |
| `pin_requerido` | 403 | La acción pide PIN y no vino |
| `pin_incorrecto` | 403 | PIN incorrecto (suma un fallo) |
| `boveda_no_legible` | 409 | Windows ya no puede abrir `ia.bin` (S-05) |
| `ordenes_apagadas` | 409 | Interruptor de órdenes apagado |
| `fuera_de_horario` | 409 | Mercado cerrado o calendario de feriados sin datos |
| `sin_precio_del_dia` | 409 | No hay precio de hoy con procedencia para el instrumento |
| `fuera_de_limite` | 422 | Supera un límite de orden (`campos` dice cuál) |
| `desvio_de_precio` | 422 | El precio límite se aleja más de lo permitido del último precio |
| `previsualizacion_vencida` | 409 | Pasaron más de 120 s desde la previsualización |
| `orden_desconocida_pendiente` | 409 | Hay una orden `desconocida` sin resolver para ese instrumento |
| `interno` | 500 | Error no previsto; sin traza hacia afuera (va al registro) |

**Los `429`, `503` y `529` de los proveedores de IA nunca se convierten en errores HTTP de la API local.** Se
traducen a estados del proveedor (§2.6), eventos `aviso` en Actividad y secciones `fallida` con su motivo; el
informe y la app siguen. La única excepción es la prueba de clave a pedido (`clave_rechazada`,
`proveedor_no_disponible`).

### 2.3 Trabajos y eventos

```python
class TipoTrabajo(StrEnum):
    INFORME_MENSUAL = "informe_mensual"       # carril calculo: los 9 pasos de abajo
    PLANES = "planes"                         # carril calculo: rehace el paquete de planes de la última corrida
    ACTUALIZAR_DATOS = "actualizar_datos"     # carril calculo: solo descarga (lo que hoy es `inversor actualizar`)
    ANALISIS_IA = "analisis_ia"               # carril ia: una versión de análisis o el reintento de una sección

class Carril(StrEnum): CALCULO = "calculo"; IA = "ia"

class EstadoTrabajo(StrEnum):
    EN_COLA = "en_cola"; CORRIENDO = "corriendo"; TERMINADO = "terminado"; FALLIDO = "fallido"
    CANCELADO = "cancelado"; INTERRUMPIDO = "interrumpido"; COLGADO = "colgado"

class Paso(StrEnum):                          # informe_mensual: "Generando… N de 9"
    RESPALDO = "respaldo"; DESCARGA = "descarga"; CALIDAD = "calidad"; METRICAS = "metricas"
    REGLAS = "reglas"; CARTERA = "cartera"; PROYECCION = "proyeccion"; PLANES = "planes"; GUARDADO = "guardado"

class OpcionesInforme(Modelo):
    descargar: bool = True
    ia: ProveedorId | None = None             # None = sin análisis con IA
    reutilizar_analistas: bool = False

class PedidoTrabajo(Modelo):                  # POST /api/v1/trabajos
    tipo: Literal["informe_mensual", "planes", "actualizar_datos"]
    opciones: OpcionesInforme = OpcionesInforme()

class PedidoAnalisis(Modelo):                 # POST /api/v1/informes/{id}/analisis
    proveedor: ProveedorId | None = None      # None = el de la configuración
    reutilizar_analistas: bool = False

class TrabajoCreado(Modelo):                  # 202
    trabajo_id: str                           # uuid4 en hexadecimal
    analisis_trabajo_id: str | None           # si se pidió IA

class Trabajo(Modelo):
    id: str; tipo: TipoTrabajo; carril: Carril; estado: EstadoTrabajo; padre_id: str | None
    creado: Momento; iniciado: Momento | None; terminado: Momento | None
    error: str | None                         # texto público, sin traza
    corrida_id: int | None
    analisis: tuple[int, int] | None          # (corrida_id, versión)
    paso_actual: str | None; pasos_hechos: int; pasos_total: int; avance: Fraccion | None
```

Transiciones: `en_cola → corriendo → terminado | fallido | cancelado | colgado`; al arrancar, `corriendo →
interrumpido`. Cancelar un trabajo terminado → `409 estado_invalido`.

**Eventos:**

```python
class TipoEvento(StrEnum):
    PASO = "paso"; DETALLE = "detalle"; AVISO = "aviso"; SECCION_LISTA = "seccion_lista"; FIN = "fin"   # se guardan
    LATIDO = "latido"; IA_AVANCE = "ia_avance"                                                          # transitorios

class DatosPaso(Modelo):        estado: Literal["empieza", "termina", "fallido", "omitido"]; duracion_ms: int | None
class DatosDetalle(Modelo):     texto: str = Field(max_length=200); avance: Fraccion | None
                                metricas: dict[str, int | float | str] = {}      # cantidades, nunca montos
class DatosLatido(Modelo):      espera: str; transcurrido_ms: int; esperado_ms: int | None
class DatosAviso(Modelo):       texto: str = Field(max_length=300); nivel: Literal["info", "aviso", "error"]
                                codigo: str | None                               # p. ej. "proveedor_saturado"
class DatosIAAvance(Modelo):    tarea: TipoTarea; seccion: SeccionIA | None; proveedor: ProveedorId; modelo: str
                                tokens_salida: int; palabras: int; transcurrido_ms: int
class DatosSeccionLista(Modelo): seccion: SeccionIA; version: int; estado: Literal["lista", "fallida", "no_disponible"]
class DatosFin(Modelo):         estado: EstadoTrabajo; corrida_id: int | None; analisis_version: int | None
                                resumen: str

class Evento(Modelo):
    trabajo_id: str
    orden: int | None                         # None en los transitorios
    momento: Momento
    tipo: TipoEvento
    paso: str                                 # Paso, o la tarea de IA ("analista_mundo", "seccion:argentina")
    datos: DatosPaso | DatosDetalle | DatosLatido | DatosAviso | DatosIAAvance | DatosSeccionLista | DatosFin
```

Formato SSE: al conectar, `retry: 2000`; cada evento guardado como `event: <tipo>` + `id: <orden>` +
`data: <Evento en JSON>`; los transitorios sin `id:`; `: ping` cada 15 s. `Last-Event-ID` reenvía los
guardados posteriores. `?tipos=paso,aviso` filtra. Más de 5 conexiones abiertas → `429 demasiados_intentos`.

### 2.4 Informe

`GET /api/v1/informes/ultimo` y `GET /api/v1/informes/{id}` devuelven `InformeAPI`: un modelo por bloque de
primer nivel de la corrida guardada, con los campos que tiene la instantánea del golden (D-16):

`version, fecha, generado, estado, corrida, criticos, avisos, fuentes, ccl, perfil, tablero, situacion,
renta_variable, acciones_ar, bonos, bonos_sin_analizar, pesos, fondos, backtests, series, recomendacion
(filas, clases, aporte, compras, sin_asignar, cambios, recortes, explicacion, riesgos), proyeccion, estres,
supuestos, planes, flujos, resumen` + `aprobada: Momento | None` + `variante_elegida: Literal["reglas",
"con_ajustes_ia"]` + `analisis: AnalisisResumen | None` + `enlaces: {html, md}`.

Fuera del contrato: `archivos` (rutas locales) e `ia` (pasa a `/analisis`). Cifras de mercado como `Cifra`.
`GET /api/v1/informes` devuelve `list[InformeResumen{id, fecha, estado, aprobada, variante_elegida,
analisis: AnalisisResumen | None}]` paginada por cursor (`?antes_de=<id>&limite=50`).

`GET /api/v1/informes/{id}/archivo.html` se sirve **como descarga** (`Content-Disposition: attachment`) y con
`Content-Security-Policy: sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:` (S-15).

### 2.5 Análisis con IA

```python
class SeccionIA(StrEnum):
    PLANES = "planes"; RESUMEN = "resumen"; ARGENTINA = "argentina"; MUNDO = "mundo"
    QUE_VIGILAR = "que_vigilar"; COSTOS = "costos"; PROPUESTA = "propuesta"

class EstadoAnalisis(StrEnum):
    EN_CURSO = "en_curso"; COMPLETO = "completo"; PARCIAL = "parcial"; FALLIDO = "fallido"
    CANCELADO = "cancelado"; REUTILIZADO = "reutilizado"
```

| Sección | Hasta E8b (flujo de hoy, E6) | Desde E8b | Contenido |
|---|---|---|---|
| `planes` | `explicar.parrafos` | herramienta `explicar` | `SeccionParrafos{parrafos: list[str]}` |
| `resumen` | `redactar.resumen` + `redactar.por_que` | `redactar_resumen` | `SeccionResumen{resumen: list[str], por_que: list[str]}` |
| `argentina` | `redactar.argentina_mes` + `argentina_anio` | `redactar_region` | `SeccionRegion{mes: str, anio: str}` |
| `mundo` | `redactar.mundo_mes` + `mundo_anio` | `redactar_region` | `SeccionRegion` |
| `que_vigilar` | `redactar.que_vigilar` | `redactar_vigilar` | `SeccionVigilar{que_vigilar: list[str]}` |
| `costos` | `no_disponible` | `redactar_costos` | `SeccionParrafos` |
| `propuesta` | `proponer` + `revisar` + recortes del código | igual | `SeccionPropuesta` (abajo) |

Los analistas (`entregar_informe`) no son secciones: sus fuentes se muestran en `argentina` (analistas de
Argentina y renta fija) y en `mundo` (analistas de Mundo y acciones).

```python
class Ajuste(Modelo):     objetivo: str; delta_pp_pedido: float; delta_pp_aplicado: float; motivo: str
class SeccionPropuesta(Modelo):
    ajustes: list[Ajuste]; razonamiento: list[str]; riesgos: list[str]
    veredicto: Literal["aprobar", "observar"] | None; objeciones: list[str]; recortes: list[str]

class SeccionAPI(Modelo):
    seccion: SeccionIA
    estado: Literal["pendiente", "generando", "lista", "fallida", "no_disponible"]
    intento: int
    contenido: SeccionParrafos | SeccionResumen | SeccionRegion | SeccionVigilar | SeccionPropuesta | None
    fuentes: dict[str, str]                   # {url: título}; solo https y solo de esta corrida
    proveedor: ProveedorId | None; modelo: str | None; respaldo_de: str | None
    duracion_ms: int | None; tokens_entrada: int | None; tokens_salida: int | None
    costo_usd: DecimalTexto | None
    motivo: str | None                        # si falló, en lenguaje común
    quitadas: int                             # frases quitadas por la regla de cifras

class ResumenProyeccion(Modelo): p10: Cifra[DecimalTexto]; p50: Cifra[DecimalTexto]; p90: Cifra[DecimalTexto]
                                 prob_meta: Cifra[float] | None
class VarianteAPI(Modelo):
    ajustes: list[Ajuste]; filas: list[FilaCartera]; compras: list[Compra]; recortes: list[str]
    proyeccion: ResumenProyeccion | None      # planes a 3 y 6 meses: no se recalculan (D-20)

class AnalisisResumen(Modelo):
    version: int; estado: EstadoAnalisis; secciones_listas: int; secciones_total: Literal[7]
    proveedor: ProveedorId | None; creado: Momento; terminado: Momento | None

class AnalisisAPI(AnalisisResumen):
    modelo: str | None; costo_usd: DecimalTexto | None; reutilizado_de: int | None
    secciones: list[SeccionAPI]; variante: VarianteAPI | None

class EleccionVariante(Modelo):               # POST /api/v1/informes/{id}/variante
    variante: Literal["reglas", "con_ajustes_ia"]
    analisis_version: int | None              # obligatorio con "con_ajustes_ia"
```

`FilaCartera` y `Compra` son los modelos de `recomendacion.filas` y `recomendacion.compras` de `InformeAPI`.
Una sección `lista` siempre tiene el texto **completo y verificado** (`06` §4); las marcas ya están reemplazadas.

### 2.6 Pasarela de IA: tipos que faltaban

Completan `15` §3 (que sigue valiendo):

```python
class ResultadoPrueba(Modelo):
    proveedor: ProveedorId; ok: bool; estado: EstadoProveedorTipo
    modelos_texto: list[str]                  # de listar_modelos()
    faltan: list[str]                         # modelos configurados que no aparecen
    aviso: str | None; latencia_ms: int
    genero: bool                              # True solo en "Probar generación"
    uso: Uso | None

class ModeloDisponible(Modelo):
    id: str; nombre: str | None; contexto_max_tokens: int | None
    capacidades: Capacidades | None; gratuito: bool | None   # None = el proveedor no lo informa

class LimitesInformados(Modelo):
    pedidos_restantes: int | None; tokens_restantes: int | None
    reinicio_pedidos: Momento | None; reinicio_tokens: Momento | None
    reintentar_en_s: float | None; alcance: Literal["minuto", "dia", "desconocido"]

class ReinicioDiario(Modelo): zona: str; hora: str = Field(pattern=r"^\d{2}:\d{2}$")       # D-26

EstadoProveedorTipo = Literal["listo", "sin_clave", "clave_rechazada", "limitado", "saturado",
                              "cuota_agotada", "sin_conexion", "sin_precio", "desactivado", "no_instalado"]

class EstadoProveedor(Modelo):
    proveedor: ProveedorId; activo: bool; nivel: Nivel; estado: EstadoProveedorTipo
    texto: str                                # el de 15 §9.2
    hasta: Momento | None                     # fin de la espera, del enfriamiento o de la cuota
    origen_clave: Literal["almacen", "entorno", "sesion_ant"] | None
    modelo_principal: str | None; modelo_economico: str | None
    limites_verificados: bool                 # False = valores de arranque
    cuota_hoy_usados: int; cuota_hoy_limite: int | None
    ultimo_error: TipoError | None

class Estimacion(Modelo):
    pedidos: int; costo_usd_min: DecimalTexto; costo_usd_max: DecimalTexto | None   # None si falta un precio
    segundos_min: int; segundos_max: int | None
    entra_en_tope: bool | None; avisos: list[str]

class IntentoFallido(Modelo):
    proveedor: ProveedorId; modelo: str; intento: int; tipo: TipoError
    http_estado: int | None; espera_s: float | None

class ErrorIA(ErrorInversor):
    codigo: Literal["sin_destino", "rechazo", "plazo_vencido", "cancelado", "tope_alcanzado"]
    intentos: list[IntentoFallido]
```

`PedidoLLM` suma `etiqueta: SeccionIA | None = None` (D-23). `Limites.reinicio_diario` pasa a
`ReinicioDiario | None` (D-26).

**Traducción de errores de los proveedores** (cada adaptador lo prueba con formas de error tomadas de la
documentación oficial):

| Señal del proveedor | `TipoError` | Qué hace la pasarela | Estado | Qué ve la persona |
|---|---|---|---|---|
| `429` por minuto o por tokens | `LIMITE_RITMO` | Espera `Retry-After` (≤ 90 s) o jitter; hasta 4 intentos; después, respaldo | `limitado` | "Límite por minuto: sigue en 20 s" |
| `429` por día, sin acceso al modelo en el nivel gratuito | `CUOTA_AGOTADA` | No reintenta; destino agotado hasta el reinicio | `cuota_agotada` | "Cuota del día agotada hasta las 04:00 — usando respaldo" |
| `429` que no se puede distinguir | `LIMITE_RITMO`; 3 seguidos tras esperar → `CUOTA_AGOTADA` por el enfriamiento | | | |
| `402` (OpenRouter sin crédito) | `CUOTA_AGOTADA` | Respaldo | `cuota_agotada` | "Sin crédito en OpenRouter — usando respaldo" |
| `503`, `529`, "overloaded" | `SOBRECARGA` | Espera con jitter; 3 seguidos abren el cortacircuito | `saturado` | "Saturado — usando respaldo" |
| `500`, `502`, `504`, corte de red, tiempo agotado | `TRANSITORIO` | Reintenta con espera | sin cambio | Solo en Actividad |
| Local: conexión rechazada | `TRANSITORIO` | Sin reintento en ese pedido; respaldo | `sin_conexion` | "Sin conexión (¿está abierto Ollama?)" |
| `401`, `403` | `CLAVE` | Sin reintento; respaldo; aviso fuerte | `clave_rechazada` | "La clave fue rechazada" |
| `400`, `404`, `413`, `422` | `PEDIDO` | Sin reintento; respaldo | sin cambio | En Actividad, con el motivo |
| Negativa del modelo | `RECHAZO` | Ni reintento ni respaldo | sin cambio | La sección dice que el modelo no la escribió |
| Salida que no valida | `SALIDA_INVALIDA` | Un reintento con el error; después, respaldo | sin cambio | En Actividad |

### 2.7 IA en la API

```python
class EstadoIAAPI(Modelo):                    # GET /api/v1/ia
    proveedores: list[EstadoProveedor]
    rutas: dict[TipoTarea, Ruta]; respaldo_general: list[ProveedorId]; respaldo_puede_gastar: bool
    tope_mensual_usd: DecimalTexto; gasto_mes_usd: DecimalTexto
    boveda_vieja: Literal["no_hay", "pendiente", "migrada"]

class ProveedorEntrada(Modelo):               # PUT /api/v1/ia/proveedores/{id}  (nunca una clave)
    activo: bool; nivel: Nivel
    modelo_principal: str | None; modelo_economico: str | None   # tienen que estar en listar_modelos()
    url_base: str | None                                          # solo openrouter (https) y local (§3, S-20)

class ClaveEntrada(Modelo):                   # PUT /api/v1/ia/claves/{id} → 200 ResultadoPrueba
    clave: SecretStr = Field(min_length=8, max_length=1000)      # sin espacios ni saltos de línea

class AgregadoTelemetria(Modelo):             # GET /api/v1/ia/telemetria?periodo=24h|30d
    proveedor: ProveedorId; modelo: str; pedidos: int; exito: Fraccion
    latencia_p50_ms: int | None; latencia_p95_ms: int | None
    errores_429: int; errores_503_529: int; respaldos: int
    tokens_entrada: int; tokens_salida: int; costo_usd: DecimalTexto
    cuota_usada: int; cuota_limite: int | None

class MigracionBoveda(Modelo):                # POST /api/v1/ia/boveda-vieja/migracion
    pin: SecretStr | None = None
    respuestas: tuple[SecretStr, SecretStr] | None = None         # uno de los dos, no ambos
# → 200 {migradas: list[ProveedorId], falta_confirmar_borrado: bool}
# GET  /api/v1/ia/boveda-vieja/preguntas → {preguntas: [str, str]}   (con sesión)
# POST /api/v1/ia/boveda-vieja/borrado {confirmacion: "BORRAR"} → 204
```

### 2.8 Escritorio, actualizaciones y salud

```python
class Salud(Modelo):                          # GET /api/v1/salud (sin sesión)
    app: Literal["inversor"]; version: str; huella: str; modo: Literal["instalado", "desarrollo", "prueba"]

class Instancia(Modelo):                      # rutas.local / "instancia.json" (solo el usuario puede leerlo)
    pid: int; puerto: int; version: str; huella: str
    token_control: str                        # secrets.token_urlsafe(32)
    datos: str                                # huella corta de la carpeta de datos
    creado: Momento

class EstadoActualizacion(StrEnum):
    DESACTIVADA = "desactivada"               # modo desarrollo
    AL_DIA = "al_dia"; BUSCANDO = "buscando"; DESCARGANDO = "descargando"
    LISTA = "lista"                           # descargada, falta aplicar
    AL_CERRAR = "al_cerrar"                   # la persona eligió "Después"
    ERROR = "error"

class ActualizacionAPI(Modelo):               # GET /api/v1/app/actualizacion
    modo: Literal["instalado", "desarrollo", "prueba"]; version: str; canal: Literal["estable", "prueba"]
    origen: str                               # con %USERPROFILE% en lugar del usuario
    automatica: bool; ultima_busqueda: Momento | None
    disponible: str | None; notas: str | None # texto de NOVEDADES.md de esa versión
    estado: EstadoActualizacion; error: str | None
    bloqueo: str | None                       # "Hay un informe generándose": no se puede aplicar ahora

class AplicarActualizacion(Modelo): momento: Literal["ahora", "al_cerrar"]
```

### 2.9 Sesión y PIN

- `POST /api/v1/sesion {k: str}` → `204` con `Set-Cookie: inversor_sesion_<puerto>=…; HttpOnly; SameSite=Strict;
  Path=/` (D-36).
- `GET /api/v1/seguridad/pin` → `{configurado: bool, bloqueado_hasta: Momento | None}`.
- `PUT /api/v1/seguridad/pin {pin_actual: SecretStr | None, pin_nuevo: SecretStr(6..64)}` → `204`.
- `POST /api/v1/seguridad/pin/olvido {confirmacion: "BORRAR"}` → `204`; efectos en S-07.

### 2.10 Costos y comisiones

```python
ClaseCosto = Literal["acciones_ar", "cedear", "bonos", "letras", "fci", "caucion", "dolar_mep", "custodia"]

class ParteCosto(Modelo):
    valor_ars: DecimalTexto | None; fraccion: Fraccion | None; procedencia: ProcedenciaAPI

class DesgloseCosto(Modelo):
    broker: BrokerId; plan: str; clase: ClaseCosto; lado: Literal["compra", "venta"]
    monto_ars: DecimalTexto
    comision: ParteCosto; derechos: ParteCosto; iva: ParteCosto
    total_ars: DecimalTexto | None; total_fraccion: Fraccion | None      # None = s/d
    minimo_actuo: bool; incierto: bool; motivo_sd: str | None

class PedidoCosto(Modelo):                    # POST /api/v1/costos/calculo
    monto_ars: DecimalTexto = Field(gt=0, le=Decimal("1e9")); clase: ClaseCosto; lado: Literal["compra", "venta"]
# → {desgloses: list[DesgloseCosto], mas_barato: BrokerId | None}

class ComisionPropia(Modelo):                 # PUT /api/v1/comisiones/{broker}/{clase}
    plan: str; campo: Literal["comision_pct", "comision_pct_venta", "minimo_ars", "incluye_derechos",
                              "incluye_iva", "suscripcion_pct", "rescate_pct", "comision_pct_anual",
                              "pct_anual", "minimo_mensual_ars"]
    valor: DecimalTexto | bool | None         # en por ciento (D-13); 0 a 10; mínimos ≥ 0
    desde: date; nota: str = Field(max_length=200, default="")
```

### 2.11 Persistencia: DDL cerrado de las migraciones 5 a 11

Reemplaza los bloques de `03` §7.2. Tablas nuevas siempre `STRICT`; dinero en `TEXT` decimal; momentos en
ISO 8601 UTC. Cada migración, con prueba sobre una base de la versión anterior con datos.

```sql
-- 5 (E5): registro de pruebas de reglas. "Regla distinta" para Holm = huella_regla distinta.
CREATE TABLE pruebas_reglas (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, corrida_id INTEGER,
    regla TEXT NOT NULL, parametros_json TEXT NOT NULL, huella_regla TEXT NOT NULL,
    ventanas_ganadas_pct REAL, cond_ventanas INTEGER NOT NULL, p_valor REAL, p_valor_holm REAL,
    cond_confianza INTEGER NOT NULL, caida_regla_pct REAL, caida_referencia_pct REAL, cond_riesgo INTEGER NOT NULL,
    exceso_primera_mitad REAL, exceso_segunda_mitad REAL, cond_estabilidad INTEGER NOT NULL,
    aprueba INTEGER NOT NULL, semilla INTEGER NOT NULL, version_motor TEXT NOT NULL) STRICT;

-- 6 (E6): trabajos, eventos, comisiones propias, auditoría, preferencias, análisis de IA y seguridad
CREATE TABLE trabajos (id TEXT PRIMARY KEY, tipo TEXT NOT NULL
    CHECK (tipo IN ('informe_mensual','planes','actualizar_datos','analisis_ia')),
    estado TEXT NOT NULL CHECK (estado IN ('en_cola','corriendo','terminado','fallido','cancelado',
                                           'interrumpido','colgado')),
    carril TEXT NOT NULL CHECK (carril IN ('calculo','ia')), padre_id TEXT REFERENCES trabajos(id),
    opciones_json TEXT NOT NULL, creado TEXT NOT NULL, iniciado TEXT, terminado TEXT, error TEXT,
    corrida_id INTEGER, analisis_id INTEGER) STRICT;
CREATE INDEX trabajos_por_carril ON trabajos (carril, creado);
CREATE TABLE eventos_trabajo (trabajo_id TEXT NOT NULL REFERENCES trabajos(id), orden INTEGER NOT NULL,
    momento TEXT NOT NULL, tipo TEXT NOT NULL CHECK (tipo IN ('paso','detalle','aviso','seccion_lista','fin')),
    paso TEXT NOT NULL, datos_json TEXT NOT NULL, PRIMARY KEY (trabajo_id, orden)) STRICT;
CREATE TABLE comisiones_persona (id INTEGER PRIMARY KEY,
    broker TEXT NOT NULL CHECK (broker IN ('balanz','cocos','iol','bull','ppi','ieb','otro')),
    plan TEXT NOT NULL, clase TEXT NOT NULL, campo TEXT NOT NULL, valor TEXT, desde TEXT NOT NULL,
    nota TEXT NOT NULL DEFAULT '', creado TEXT NOT NULL) STRICT;
CREATE TABLE auditoria (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, accion TEXT NOT NULL, objeto TEXT,
    detalle_json TEXT NOT NULL, hash_anterior TEXT NOT NULL, hash TEXT NOT NULL) STRICT;
CREATE TABLE preferencias (clave TEXT PRIMARY KEY, valor_json TEXT NOT NULL, actualizado TEXT NOT NULL) STRICT;
CREATE TABLE analisis_ia (id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id),
    version INTEGER NOT NULL, trabajo_id TEXT, proveedor TEXT, modelo TEXT,
    estado TEXT NOT NULL CHECK (estado IN ('en_curso','completo','parcial','fallido','cancelado','reutilizado')),
    creado TEXT NOT NULL, terminado TEXT, costo_usd TEXT, reutilizado_de INTEGER REFERENCES analisis_ia(id),
    variante_json TEXT, UNIQUE (corrida_id, version)) STRICT;
CREATE TABLE secciones_ia (id INTEGER PRIMARY KEY, analisis_id INTEGER NOT NULL REFERENCES analisis_ia(id),
    seccion TEXT NOT NULL CHECK (seccion IN ('planes','resumen','argentina','mundo','que_vigilar','costos',
                                             'propuesta')),
    intento INTEGER NOT NULL, estado TEXT NOT NULL CHECK (estado IN ('lista','fallida','no_disponible')),
    contenido_json TEXT, fuentes_json TEXT NOT NULL DEFAULT '{}', proveedor TEXT, modelo TEXT, respaldo_de TEXT,
    motivo TEXT, duracion_ms INTEGER, tokens_entrada INTEGER, tokens_salida INTEGER, costo_usd TEXT,
    quitadas INTEGER NOT NULL DEFAULT 0, creado TEXT NOT NULL, UNIQUE (analisis_id, seccion, intento)) STRICT;
CREATE TABLE elecciones_variante (id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id),
    variante TEXT NOT NULL CHECK (variante IN ('reglas','con_ajustes_ia')), analisis_version INTEGER,
    momento TEXT NOT NULL) STRICT;
CREATE TABLE contadores_seguridad (clave TEXT PRIMARY KEY, fallos INTEGER NOT NULL, bloqueado_hasta TEXT,
    actualizado TEXT NOT NULL) STRICT;        -- PIN y migración de bóveda (S-06); ninguna ruta lo expone

-- 7 (E6): protección de la historia. "Sin borrar" = BEFORE DELETE … RAISE(ABORT, '<mensaje en español>').
-- corridas: sin borrar; UPDATE OF json, fecha, estado, creado → ABORT WHEN OLD.json <> '{}'           (D-07)
--           UPDATE OF aprobada → ABORT WHEN OLD.aprobada IS NOT NULL                                   (D-08)
-- recomendaciones, paquetes_plan, plan_posiciones, plan_resultados, validaciones_plan, aportes, perfiles,
-- operaciones, auditoria, llamadas_ia, comisiones_persona, secciones_ia, elecciones_variante:
--           sin borrar y sin modificar
-- planes:   sin borrar; solo se puede modificar `estado`
-- ordenes:  sin borrar; solo `estado`, `actualizado`, `respuesta_json`, `external_id` (y desde la 11, `motivo`)
-- analisis_ia: sin borrar; UPDATE OF estado → ABORT WHEN OLD.estado NOT IN ('en_curso','parcial');
--           UPDATE OF variante_json → ABORT WHEN OLD.variante_json IS NOT NULL;
--           las demás columnas, salvo terminado y costo_usd, no se modifican

-- 8 (E8a): telemetría por intento (sin contenido: `respuesta` queda NULL, D-09), cuota diaria y caché
ALTER TABLE llamadas_ia ADD COLUMN momento TEXT;      ALTER TABLE llamadas_ia ADD COLUMN trabajo_id TEXT;
ALTER TABLE llamadas_ia ADD COLUMN proveedor TEXT;    ALTER TABLE llamadas_ia ADD COLUMN modelo TEXT;
ALTER TABLE llamadas_ia ADD COLUMN nivel TEXT;        ALTER TABLE llamadas_ia ADD COLUMN tarea TEXT;
ALTER TABLE llamadas_ia ADD COLUMN seccion TEXT;      ALTER TABLE llamadas_ia ADD COLUMN estado TEXT;
ALTER TABLE llamadas_ia ADD COLUMN tipo_error TEXT;   ALTER TABLE llamadas_ia ADD COLUMN http_estado INTEGER;
ALTER TABLE llamadas_ia ADD COLUMN intento INTEGER;   ALTER TABLE llamadas_ia ADD COLUMN respaldo_de TEXT;
ALTER TABLE llamadas_ia ADD COLUMN desde_cache INTEGER;
ALTER TABLE llamadas_ia ADD COLUMN latencia_ms INTEGER;
ALTER TABLE llamadas_ia ADD COLUMN primer_token_ms INTEGER;
ALTER TABLE llamadas_ia ADD COLUMN entrada_cacheada INTEGER;
ALTER TABLE llamadas_ia ADD COLUMN busquedas INTEGER;
CREATE INDEX llamadas_ia_por_momento ON llamadas_ia (momento);
CREATE TABLE cuota_ia (proveedor TEXT NOT NULL, clave_huella TEXT NOT NULL, modelo TEXT NOT NULL,
    dia TEXT NOT NULL, pedidos INTEGER NOT NULL, tokens INTEGER NOT NULL,
    PRIMARY KEY (proveedor, clave_huella, modelo, dia)) STRICT;
CREATE TABLE cache_ia (clave TEXT PRIMARY KEY, respuesta_json TEXT NOT NULL, creado TEXT NOT NULL,
    expira TEXT NOT NULL) STRICT;

-- 9 (E8b): reutilización por huella y resultados de analistas
ALTER TABLE analisis_ia ADD COLUMN huella_foto TEXT;
ALTER TABLE analisis_ia ADD COLUMN huella_config TEXT;
ALTER TABLE analisis_ia ADD COLUMN huella_textos TEXT;
ALTER TABLE analisis_ia ADD COLUMN analistas_de INTEGER;   -- versión cuyos analistas se reutilizaron
CREATE INDEX analisis_ia_por_huella ON analisis_ia (huella_foto, huella_config, huella_textos);
CREATE TABLE resultados_analistas (id INTEGER PRIMARY KEY, analisis_id INTEGER NOT NULL REFERENCES analisis_ia(id),
    tarea TEXT NOT NULL, contenido_json TEXT NOT NULL, fuentes_json TEXT NOT NULL, creado TEXT NOT NULL,
    UNIQUE (analisis_id, tarea)) STRICT;      -- sin borrar y sin modificar

-- 10 (E12): tenencias importadas (del archivo solo se guarda la huella: el nombre puede tener datos personales)
ALTER TABLE tenencias ADD COLUMN importacion_id INTEGER;
ALTER TABLE tenencias ADD COLUMN fila_origen INTEGER;
ALTER TABLE tenencias ADD COLUMN precio_promedio TEXT;
CREATE TABLE importaciones_tenencias (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, archivo_huella TEXT NOT NULL,
    filas INTEGER NOT NULL, mapeo_id INTEGER, estado TEXT NOT NULL) STRICT;
CREATE TABLE mapeos_importacion (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, broker TEXT,
    columnas_json TEXT NOT NULL, creado TEXT NOT NULL) STRICT;

-- 11 (E13): órdenes con idempotencia y límites de solo agregar
ALTER TABLE ordenes ADD COLUMN uuid TEXT;              ALTER TABLE ordenes ADD COLUMN broker TEXT;
ALTER TABLE ordenes ADD COLUMN lado TEXT;              ALTER TABLE ordenes ADD COLUMN moneda TEXT;
ALTER TABLE ordenes ADD COLUMN plazo TEXT;             ALTER TABLE ordenes ADD COLUMN precio_limite TEXT;
ALTER TABLE ordenes ADD COLUMN monto_ars TEXT;         ALTER TABLE ordenes ADD COLUMN vence TEXT;
ALTER TABLE ordenes ADD COLUMN ultimo_precio TEXT;     ALTER TABLE ordenes ADD COLUMN ultimo_precio_momento TEXT;
ALTER TABLE ordenes ADD COLUMN comision_estimada_json TEXT;
ALTER TABLE ordenes ADD COLUMN plan_id INTEGER;        ALTER TABLE ordenes ADD COLUMN motivo TEXT;
CREATE UNIQUE INDEX ordenes_por_uuid ON ordenes (uuid);
CREATE TABLE config_ordenes (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, habilitadas INTEGER NOT NULL,
    entorno_real_habilitado INTEGER NOT NULL, max_por_orden_ars TEXT NOT NULL, max_por_dia_ars TEXT NOT NULL,
    max_ordenes_por_dia INTEGER NOT NULL, desvio_precio_max_pct TEXT NOT NULL, motivo TEXT NOT NULL) STRICT;
    -- de solo agregar; vale la última fila; sin filas = órdenes apagadas
```

Las columnas viejas de `ordenes` (`precio`, `monto` en `REAL`) se siguen llenando para compatibilidad; los
cálculos usan las nuevas en texto decimal.

### 2.12 Órdenes (E13)

Alcance cerrado: **solo compras**, **solo con precio límite**, **solo liquidadas en pesos**, en PPI. Ventas y
órdenes en dólares quedan fuera de la versión 3.

```python
class EstadoOrden(StrEnum):
    BORRADOR = "borrador"; PREVISUALIZADA = "previsualizada"; CONFIRMADA = "confirmada"; ENVIADA = "enviada"
    ACEPTADA = "aceptada"; PARCIAL = "parcial"; EJECUTADA = "ejecutada"; CANCELADA = "cancelada"
    VENCIDA = "vencida"; RECHAZADA = "rechazada"; DESCARTADA = "descartada"; DESCONOCIDA = "desconocida"

class PedidoPrevisualizacion(Modelo):         # POST /api/v1/ordenes/previsualizacion
    ticker: str; cantidad: int = Field(gt=0); precio_limite: DecimalTexto = Field(gt=0)
    plazo: str                                # uno de los que liste el ADR de PPI; sin valor por defecto
    entorno: Literal["prueba", "real"]
    corrida_id: int | None = None; plan_id: int | None = None

class OrdenAPI(Modelo):
    id: str                                   # uuid4: también es la clave de idempotencia
    entorno: Literal["prueba", "real"]; broker: Literal["ppi"]; ticker: str; lado: Literal["compra"]
    cantidad: int; precio_limite: DecimalTexto; moneda: Literal["ARS"]; plazo: str
    monto_estimado_ars: DecimalTexto; comision_estimada: DesgloseCosto | None
    ultimo_precio: Cifra[DecimalTexto]; estado: EstadoOrden; vence: Momento
    external_id: str | None; motivo: str | None; creada: Momento; actualizada: Momento

class Confirmacion(Modelo):                   # POST /api/v1/ordenes/{id}/confirmacion → 202 OrdenAPI
    revisado: Literal[True]; pin: SecretStr | None = None          # obligatorio en "real"
```

Otras rutas: `POST /ordenes/{id}/descarte`, `POST /ordenes/{id}/consulta` (pregunta el estado a PPI),
`POST /ordenes/{id}/cancelacion`, `GET /ordenes`, `GET /ordenes/{id}`, `PUT /ordenes/interruptor
{habilitadas: bool, entorno_real: bool, pin: SecretStr | None}` (apagar nunca pide PIN; habilitar el entorno
real, sí), `PUT /ordenes/limites {…, pin: SecretStr}` (siempre con PIN; agrega una fila a `config_ordenes`).

---

## 3. Blindajes de seguridad (casos borde que se cierran antes de escribir código)

| # | Caso | Riesgo | Control | Prueba | Etapa |
|---|---|---|---|---|---|
| S-01 | **Hoy** `GET /api/sesion` entrega el token a cualquier proceso local que mande la cabecera `Host` correcta | Otro usuario de Windows o un programa local hace cualquier `POST` | D-37: toda ruta vieja exige la cookie desde E6 | `test_sesion.py` llama a cada ruta vieja sin cookie → 401 | E6 |
| S-02 | **Hoy** `GET /api/ia/preguntas` devuelve las preguntas de recuperación sin token | Ayuda a adivinar las respuestas | Con sesión; en E8a pasa a `/ia/boveda-vieja/preguntas` | ídem | E6 |
| S-03 | **Hoy** `GET /api/estado` devuelve el informe completo (aporte incluido) sin token | Privacidad frente a otro usuario local | Con sesión | ídem | E6 |
| S-04 | La migración de `ia.bin` usaría `recuperar()`, que **reescribe** el archivo con una contraseña nueva | Un fallo a mitad deja la bóveda vieja cambiada | La migración usa una lectura que no escribe (`leer_con_pin`, `leer_con_respuestas`); escribe en `keyring`, relee y compara; si algo no coincide, borra lo que escribió en `keyring` y deja `ia.bin` intacto; `ia.bin` se borra solo con `BORRAR` | `test_migracion_boveda.py` con fallo inyectado en cada paso | E8a |
| S-05 | Si se restableció la contraseña de Windows desde afuera, DPAPI ya no abre `ia.bin` y **todo PIN parece incorrecto** | La persona prueba PIN tras PIN y se bloquea sin motivo | Antes de pedir el PIN se descifran las preguntas (solo DPAPI, sin PIN): si eso falla → `409 boveda_no_legible` ("Windows ya no puede abrir tus claves anteriores; volvé a cargarlas") y no se cuenta un fallo | `test_migracion_boveda.py` con DPAPI simulada rota | E8a |
| S-06 | El contador de fallos del PIN estaba en `preferencias`, que se escribe con `PUT /preferencias/{clave}` | Cualquiera con la sesión borra el contador y prueba PIN sin espera | Tabla `contadores_seguridad`, sin ruta que la escriba; también cuenta los fallos de la migración de la bóveda (mismo esquema: 5 libres, después 30 s que se duplican hasta 15 min) | `test_pin.py`: `PUT /preferencias/pin_fallos` → 422 y el bloqueo sigue | E8a |
| S-07 | "Olvidé el PIN" | Alguien con la sesión abierta resetea el PIN y opera en real | El olvido borra el PIN **y** las claves de PPI, apaga las órdenes, deshabilita el entorno real y exige otra orden completa en prueba antes de volver a habilitarlo; queda en auditoría | `test_pin.py` | E8a, E13 |
| S-08 | PIN de la app y contraseña de la bóveda vieja (mínimo 4) | Confundirlos o reutilizar uno débil | Son cosas distintas: la contraseña vieja solo sirve para migrar; el PIN de la app es nuevo, de 6 a 64 caracteres, `scrypt` | `test_pin.py` | E8a |
| S-09 | Credenciales demasiado largas para el Administrador de credenciales (el valor guardado tiene un tope de unos 2.560 bytes) | Error opaco al guardar o valor cortado | Claves de 8 a 1.000 caracteres, sin espacios (`ClaveEntrada`); error claro si no entra; los tokens de sesión de PPI **nunca** se guardan (solo en memoria) | `test_almacen.py` | E8a, E13 |
| S-10 | `keyring` cae en un backend que no cifra (por ejemplo, uno de archivos) | Claves en texto plano | D-38: backend explícito; cualquier otra clase → no se guarda nada y la interfaz lo dice | `test_almacen.py` + `--autoprueba` | E8a, E7b |
| S-11 | Claves que salen por bibliotecas: `httpx`/`httpx2` y los SDK registran la URL del pedido en `INFO`/`DEBUG`; una clave en la consulta (`?key=`) quedaría escrita | Clave en el registro | Registradores `httpx*`, `httpcore*`, `anthropic`, `openai`, `google_genai`, `urllib3`, `uvicorn.access` en `WARNING`; Gemini siempre con la cabecera `x-goog-api-key`, nunca `?key=`; patrones nuevos del filtro: `[?&]key=[^&\s]+`, `sk-or-v1-[A-Za-z0-9]{20,}`, `ya29\.[\w\-]+`, `"(api_key\|apiKey\|token)"\s*:\s*"[^"]+"`, `inversor_sesion_\d+=\S+` | `test_redaccion.py` con un pedido simulado de cada SDK en nivel `DEBUG` | E6, E8a |
| S-12 | Mensajes de error armados con `str(excepcion)` | La excepción del SDK puede traer cabeceras o cuerpo | `ErrorLLM.mensaje_publico` se arma desde la clasificación, nunca desde `str(e)`; la excepción cruda va solo al registro, después del filtro; nunca se registran `locals()` (tampoco al volcar las pilas de un trabajo `colgado`) | `test_redaccion.py` | E8a |
| S-13 | Eventos, exportación de Actividad, diagnóstico y telemetría | Montos de la persona o rutas con el usuario | Modelos de §2.3 sin campos de monto; `DatosDetalle.metricas` solo cantidades; rutas con `%USERPROFILE%`; prueba que genera una corrida con montos y rutas reconocibles y busca en eventos, exportación, telemetría y diagnóstico | `test_eventos_sin_datos.py` | E6, E8a |
| S-14 | Un respaldo de IA manda los datos a un proveedor que la persona no activó, o gasta | Privacidad y dinero | Solo proveedores `activo` (T23); un pago sin precio con fuente no se usa (D-25) | `test_pasarela_respaldo.py` | E8a |
| S-15 | `archivo.html` del informe servido con el origen de la app | Un texto mal escapado ejecutaría código con la sesión | Descarga con `sandbox` (§2.4) | `test_estaticos.py` | E6 |
| S-16 | Cookie compartida entre puertos | Sesiones que se pisan | D-36 | `test_sesion.py` con dos servidores | E6 |
| S-17 | `url_base` local que dice `localhost` pero resuelve a otra dirección | Fuga de datos | Se resuelve antes de conectar y solo se acepta si todas las direcciones son de la propia máquina (`127.0.0.0/8`, `::1`) | `test_config_ia.py` | E8a |
| S-18 | Claves de PPI de prueba usadas contra el entorno real o al revés; URL del broker cambiada por configuración | Órdenes reales sin querer o claves enviadas a otro servidor | Direcciones de PPI fijas en el código por entorno (no configurables); el adaptador toma las claves por nombre de entorno (`ppi.prueba.*` o `ppi.real.*`) y nunca mezcla | `test_ordenes.py` | E13 |
| S-19 | Doble clic, dos pedidos o reinicio a mitad del envío | Orden duplicada | Transiciones con `UPDATE … WHERE id=? AND estado=?` y `rowcount == 1`; una segunda confirmación → `409 estado_invalido`; el envío lleva el `uuid` si la API de PPI acepta un identificador propio; al arrancar, toda orden `enviada` o `desconocida` se consulta antes de habilitar envíos | `test_ordenes.py` (concurrencia con dos hilos) | E13 |
| S-20 | La API de PPI no acepta un identificador propio | No se puede consultar "por identificador" | Una orden `desconocida` se resuelve buscando en las órdenes del día de la cuenta una con el mismo instrumento, lado, cantidad y precio creada después de `confirmada`; si hay cero o más de una, queda `desconocida` y bloquea nuevas órdenes de ese instrumento hasta que la persona la resuelva a mano | `test_ordenes.py` | E13 |
| S-21 | Falta un dato para decidir (precio de hoy, calendario de feriados, horario) | Orden con datos viejos | Se cierra a lo seguro: `sin_precio_del_dia`, `fuera_de_horario` | `test_ordenes.py` | E13 |
| S-22 | Previsualización vieja confirmada mucho después | Precio que ya no vale | Vence a los 120 s (`previsualizacion_vencida`) | `test_ordenes.py` con reloj falso | E13 |
| S-23 | Límites o interruptor cambiados por la ruta genérica de preferencias | Saltear el PIN | Viven en `config_ordenes`, que solo escribe `PUT /ordenes/limites` (con PIN) y `PUT /ordenes/interruptor` | `test_ordenes.py` | E13 |
| S-24 | Actualizar o cerrar con una orden en curso | Estado perdido | No se aplica una actualización con una orden `confirmada`, `enviada` o `desconocida` (`operacion_en_curso`); al cerrar, se avisa | `test_actualizaciones.py` | E7b, E13 |

---

## 4. Orden de implementación y riesgos de integración

### 4.1 Orden (de menor a mayor dependencia)

`E0 → E1 → E2 → E3 → E4 → E5 → E5b → E6 → E7a → E7b → E8a → E8b → E9 → E10 → E11 → E12 → E13 → E14`

| Etapa | Depende de | Por qué en este lugar | Lo que deja congelado (cambiarlo después exige ADR) |
|---|---|---|---|
| E0 | — | Herramientas, reglas, prueba de humo (D-03) | Versión de Python; cliente HTTP (D-02) |
| E1 | E0 | Sin golden no se puede mover código con seguridad | Golden (solo cambia donde una etapa lo autoriza) |
| E2 | E1 | Capas antes de tipar: si no, se tipa código que se va a mover | Paquetes y contratos de import-linter |
| E3 | E2 | Configuración y tipos de dinero antes de fuentes y motor | Modelos de configuración (`Perfil`, `Universo`, …) |
| E4 | E3 | Las fuentes usan `Procedencia` y la configuración tipada | Migración 4; `disponible_en` |
| E5 | E4 | El motor usa rezagos (E4) | Migración 5; generador y semillas |
| E5b | E5 | Los costos usan las compras con `Decimal` de E5 | `CatalogoComisiones`, `DesgloseCosto` |
| E6 | E5b | La API expone costos y trabajos; define `PasarelaIA` (D-21) | `/api/v1` y `codigo/openapi.json` (desde acá, solo cambios que agregan) |
| E7a | E6 | La ventana muestra lo que sirve la API nueva | Mutex, `instancia.json`, `Rutas` |
| E7b | E7a + SDK de .NET | Empaquetar una ventana que ya anda; desde acá todo llega por actualización | Identidad del paquete (`packId`), carpetas |
| E8a | E7b | `keyring` dentro del ejecutable se prueba con `--autoprueba` | `PasarelaIA`, `ProveedorLLM`, `ConfigIA` |
| E8b | E8a | El grafo en paralelo necesita el limitador | Secciones y herramientas por sección |
| E9 | E8b | La interfaz nueva se genera de un OpenAPI ya completo | Tokens y componentes base |
| E10 | E9 | Pantallas sobre la base | Rutas de la interfaz |
| E11 | E10 | Pulir lo que existe | Referencias visuales |
| E12 | E11 | Pantalla nueva sobre el sistema terminado | Migración 10 |
| E13 | E12 + decisión de la persona | Órdenes sobre tenencias reales | Migración 11; ADR de PPI |
| E14 | E13 o E12 | Cierre | Versión 3.0.0 |

Reglas para no rehacer trabajo: una migración unida a `main` no se edita nunca; desde E6 el OpenAPI solo crece
(un cambio que rompe exige ADR y actualizar la interfaz vieja en la misma rama); los casos de uso nunca importan
un SDK ni `velopack`.

### 4.2 Módulos con más riesgo al integrarse

| # | Módulo | Riesgo | Mitigación | Se detecta en |
|---|---|---|---|---|
| R-1 | `pywebview` + `pythonnet` con Python 3.14 | Sin versión compatible: obliga a bajar Python a mitad de camino | Prueba de humo de E0 (D-03) | E0 |
| R-2 | PyInstaller con `numpy`, `scipy`, `keyring`, `pywebview` | Módulos que faltan en el ejecutable, tamaño, falsos positivos del antivirus | Humo de E0; `--autoprueba` importa todo; análisis de Defender en cada publicación | E0, E7b |
| R-3 | Velopack con origen en carpeta local desde Python | Si no lo soporta, cambia el diseño de actualizaciones | Verificación chica al empezar E7b, antes de escribir nada (parar si falla) | E7b |
| R-4 | Uvicorn en un hilo + `pywebview` en el hilo principal + SSE dentro de WebView2 | Bloqueos al cerrar, eventos que llegan en tandas | Prueba de cierre con un trabajo corriendo; prueba de que un evento llega a la página en ≤ 1 s | E7a |
| R-5 | SQLite con cuatro escritores (dos carriles, telemetría, API) | `database is locked` | D-15; prueba de carga con los cuatro escribiendo 60 s | E6, E8a |
| R-6 | Clasificación de errores de cada proveedor sin llamadas reales | Un `429` mal clasificado (ritmo o cuota) arruina el respaldo | Formas tomadas de la documentación oficial y grabadas en pruebas; la persona corre una prueba real corta con su permiso | E8a |
| R-7 | Grafo de IA en paralelo con nivel gratuito | Más `429` en vez de más rapidez | El limitador manda; prueba "5 pedidos por minuto sin ningún `429` propio" (`15` §15) | E8b |
| R-8 | Separar `analitica.py` (lectura + cálculo mezclados) | Diferencias en el golden | Un área por commit con golden en cero | E2 |
| R-9 | Simulación vectorizada | Resultados que cambian más de lo autorizado | Criterio de equivalencia estadística (≤ 2%) | E5 |
| R-10 | API real de PPI | Desconocida hasta el ADR | ADR aprobado antes de escribir el adaptador | E13 |

---

## 5. Cómo se demuestra que cada bloque quedó terminado

**Siempre** (desde E0), al final de cada etapa y en este orden:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1
```

Antes de E0 (sin `uv`), la verificación es la suite actual desde `codigo/`:

```powershell
python -m unittest discover -s tests -t .
```

Además, el comando propio de cada etapa (todos tienen que terminar con código de salida 0; la salida resumida va
al informe). Las pruebas de propiedades usan dos perfiles de Hypothesis definidos en `codigo/tests/conftest.py`:
`rapido` (50 ejemplos, el de siempre) y `completo` (500, el de los criterios).

| Etapa | Comando del agente | Qué demuestra | La persona |
|---|---|---|---|
| E0 | `uv --version` · `uv sync --frozen` · `uv run pytest` (218 + las nuevas) · `uv run pytest -k correccion_e0` en el commit de la prueba (falla) y en el del arreglo (pasa) · `uv run python scripts/humo_factibilidad.py` (D-03; deja `%TEMP%\inversor-humo\resultado.json` con las tres comprobaciones en `ok` y borra la credencial de prueba) | Entorno, correcciones con prueba, factibilidad de ventana, `keyring` y empaquetado con el Python elegido | Abrir desde el ícono; ver que se abrió la ventana de humo |
| E1 | `uv run pytest -m golden` dos veces seguidas (0 diferencias) · `uv run pytest -m golden --durations=0` (≤ 60 s) · `uv run pytest codigo/tests/test_guardia_datos.py` | Golden determinista y que no lee datos reales | — |
| E2 | `uv run pytest -m golden` · `uv run lint-imports` · `uv run pytest codigo/tests/arquitectura` (tamaño de archivos y prohibiciones) | Cero diferencias, capas | Abrir desde el ícono |
| E3 | `uv run mypy codigo/inversor/nucleo codigo/inversor/config` · `uv run pytest codigo/tests/unidad/config codigo/tests/integracion/test_cli_errores.py` | Tipos y errores legibles (código 2) | — |
| E4 | `uv run pytest codigo/tests/contratos` · `uv run pytest -m golden` | 7 casos por fuente, golden sin descarga | Opcional: descarga real a `%TEMP%\inversor-e4` |
| E5 | `uv run pytest codigo/tests/propiedades --hypothesis-profile=completo` · `uv run pytest -m lento codigo/tests/rendimiento` · `uv run inversor calibrar --base-sintetica` | Propiedades, presupuestos, calibración | `uv run inversor calibrar` con sus datos |
| E5b | `uv run pytest codigo/tests/propiedades/test_costos.py --hypothesis-profile=completo` · `uv run pytest -m golden` · `uv run inversor costos` · `uv run pytest codigo/tests/seguridad/test_ia_minimizacion.py` | Costos correctos y sin fugas | Revisar el catálogo |
| E6 | `uv run pytest codigo/tests/seguridad codigo/tests/integracion/api` · `uv run python scripts/exportar_openapi.py --verificar` · `uv run pytest -m golden` | Seguridad (incluidos S-01 a S-03), contrato, compatibilidad | Recorrer la interfaz vieja |
| E7a | `uv run pytest codigo/tests/integracion/escritorio` · lista de `11` §10.1 con capturas · línea `arranque_ms` del registro ≤ 2500 | Instancia única y reemplazo entre procesos reales | Abrir, anclar, cerrar |
| E7b | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\empaquetar.ps1` · `dist\Inversor\Inversor.exe --autoprueba "$env:TEMP\autoprueba.json"` · `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\probar_actualizacion.ps1` · `& "$env:ProgramFiles\Windows Defender\MpCmdRun.exe" -Scan -ScanType 3 -File "$PWD\dist\Inversor" -DisableRemediation` | Ejecutable completo, instalar y actualizar conservando datos, sin hallazgos | `scripts\publicar.ps1`, instalar, importar |
| E8a | `uv run pytest codigo/tests/pasarela codigo/tests/seguridad` · `uv run pytest codigo/tests/integracion/test_migracion_boveda.py` | Los criterios de `15` §15 y S-04 a S-14 | Migrar claves, "Probar conexión" |
| E8b | `uv run pytest codigo/tests/ia_grafo` · `uv run inversor evaluar-ia --simulada` | Grafo, reutilización, regla de cifras por sección | Mirar Actividad; autorizar o no la evaluación real |
| E9 | `npm --prefix interfaz ci --ignore-scripts` · `npm --prefix interfaz run verificar` (tsc, eslint, prettier, vitest) · `npm --prefix interfaz run build` · `npx --prefix interfaz playwright test --project=a11y` | Base, componentes, accesibilidad | — |
| E10 | `npx --prefix interfaz playwright test --project=e2e` (recorridos 1 a 11 y 14 a 17) · `git grep -n -E "innerHTML\|dangerouslySetInnerHTML" -- interfaz/src` (sin resultados) · `Test-Path software/web/motor.js` (`False`) | Pantallas y retiro de lo viejo | Usar la app un mes |
| E11 | `uv run python scripts/validar_paleta.py` · `npx --prefix interfaz playwright test --project=visual` | Paleta y regresión visual | Revisar la lámina de íconos |
| E12 | `npx --prefix interfaz playwright test --project=e2e -g "tenencias"` · `uv run pytest codigo/tests/propiedades/test_aporte.py --hypothesis-profile=completo` | Recorrido 12 y propiedad del aporte | Importar su CSV |
| E13 | `uv run pytest codigo/tests/ordenes` · `npx --prefix interfaz playwright test --project=e2e -g "orden"` | `09` §8.5 y S-18 a S-24 | Orden en el entorno de prueba |
| E14 | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1` · `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\probar_actualizacion.ps1` · lista completa de `11` §10.1 | Versión final | Publicar 3.0.0 |

Una etapa está terminada solo si `verificar.ps1` y el comando de su fila terminan en 0 y su salida está en el
informe (`00` §6). Si un comando de la tabla no se puede correr tal cual (por ejemplo, una carpeta de pruebas con
otro nombre), el agente lo dice en el informe con el comando equivalente que usó.
