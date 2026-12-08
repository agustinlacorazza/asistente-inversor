# 15 · Pasarela de modelos de IA: varios proveedores, cuotas y respaldo

Pedido de la persona (08/12/2026): una capa de integración común para todos los proveedores de IA (Gemini,
Claude, OpenAI, OpenRouter y modelos locales con Ollama o LM Studio) que contemple los límites reales del nivel
gratuito y de los planes pagos por consumo, para que la app nunca quede bloqueada por un `429` o un `503`. Lo
construye la etapa **E8a**. La forma de usar la pasarela para que el análisis sea rápido y por secciones está
en `14_informe_ia_y_actividad.md` (E8b).

Este documento manda sobre `06_ia.md` §3 (contratos) y §7 (proveedores, tiempos y reintentos). El resto de
`06` (rol de la IA, regla de cifras, datos que salen, inyección, tope de gasto) sigue igual y se aplica a
**todos** los proveedores, incluidos OpenRouter y los locales.

## 1. Requisitos

1. **Interfaz única** para todos los proveedores (`generar`, `transmitir`, `probar_conexion`), con
   configuración por proveedor: clave (en el almacén cifrado, §11), modelo principal, modelo económico, nivel
   (`free_tier`, `paid_tier` o `local`).
2. **Enrutamiento por tarea** (análisis profundo o tarea liviana y frecuente) y **respaldo automático** en el
   orden que elija la persona, cuando un proveedor falla o agota su cuota.
3. **Limitador** por proveedor, modelo y clave (pedidos por minuto, tokens por minuto, pedidos por día,
   concurrencia y espaciado mínimo según el nivel).
4. **Reintentos** con espera exponencial y jitter que respetan `Retry-After`, con un máximo antes de pasar al
   respaldo.
5. **Prueba de conexión liviana** que no gasta cuota; **caché y deduplicación** de pedidos idénticos;
   **telemetría local** y un estado claro en la interfaz ("Cuota alcanzada — usando respaldo") que nunca frena
   el resto de la app.

## 2. Ubicación en la arquitectura

```text
aplicacion/
├── puertos.py                 # ProveedorLLM, PasarelaIA (Protocol) y sus tipos (§3)
└── ia.py                      # casos de uso: SOLO hablan con PasarelaIA
adaptadores/ia/
├── proveedores/
│   ├── gemini.py              # google-genai
│   ├── claude.py              # anthropic
│   ├── openai.py              # openai (Responses)
│   ├── openrouter.py          # openai con url_base de OpenRouter
│   ├── local.py               # openai con url_base de Ollama / LM Studio (solo 127.0.0.1)
│   └── simulado.py            # pruebas: latencias y errores programables
└── pasarela/
    ├── pasarela.py            # implementa PasarelaIA: orquesta todo lo de abajo
    ├── enrutador.py           # tarea → candidatos filtrados (§5)
    ├── limitador.py           # cubos de pedidos y tokens, cuota diaria, concurrencia (§6)
    ├── reintentos.py          # espera exponencial + jitter + Retry-After (§7)
    ├── circuito.py            # cortacircuito por destino (§7.3)
    ├── errores.py             # clasificación común de errores (§7.1)
    ├── cache.py               # deduplicación en vuelo y ventana de caché (§8)
    └── telemetria.py          # registro por intento y agregados (§9)
config/modelos_ia.py           # ConfigIA y submodelos (§4)
```

- **Sin dependencias nuevas.** OpenRouter, Ollama y LM Studio ofrecen puntos compatibles con la API de OpenAI,
  así que se usan con el paquete `openai` y otra `url_base`. Al implementar, el agente lo verifica en la
  documentación oficial de cada uno; si algo no es compatible, para y pregunta.
- **Descartado LiteLLM** y pasarelas similares: dependencia grande, con muchos cambios por semana, para una
  necesidad acotada. Además rompería la lista cerrada (`03` §2). Ver ADR-023 en `02`.
- **Los reintentos internos de cada SDK se apagan** (`max_retries=0` o su equivalente): todos los reintentos
  los hace la pasarela, para no esperar dos veces ni ocultar los `429`.

## 3. Contratos

```python
class Nivel(StrEnum):
    GRATUITO = "free_tier"        # p. ej., Google AI Studio sin facturación, modelos ":free" de OpenRouter
    PAGO = "paid_tier"            # pago por consumo, con los límites de su escalón
    LOCAL = "local"               # Ollama / LM Studio: sin costo ni cuota

class TipoTarea(StrEnum):         # una por rol de 06 §2, más las livianas
    ANALISTA_ARGENTINA = "analista_argentina"
    ANALISTA_MUNDO = "analista_mundo"
    ANALISTA_ACCIONES = "analista_acciones"
    ANALISTA_RENTA_FIJA = "analista_renta_fija"
    ESTRATEGA = "estratega"
    REVISOR_RIESGO = "revisor_riesgo"
    REDACTOR = "redactor"
    VERIFICADOR = "verificador"
    EXPLICAR_PLANES = "explicar_planes"
    REPARAR_SALIDA = "reparar_salida"        # corregir una salida que no validó (06 §3)
    RESUMEN_CORTO = "resumen_corto"          # una línea para el historial y los avisos
    PRUEBA = "prueba"                        # "Probar generación" (§10)

class Capacidades(BaseModel):
    busqueda_web: bool
    salida_estructurada: bool
    transmision: bool
    cache_prompt: bool
    razonamiento: bool
    contexto_max_tokens: int | None

class Mensaje(BaseModel):
    rol: Literal["sistema", "usuario", "asistente"]
    texto: str

class PedidoLLM(BaseModel):
    tarea: TipoTarea
    mensajes: list[Mensaje]
    prefijo_comun: int = 0            # cuántos mensajes iniciales son iguales entre tareas (caché de prompt, 14 §5)
    esquema: dict[str, Any] | None    # salida estructurada (JSON Schema generado de Pydantic)
    herramienta: str | None
    esfuerzo: Literal["bajo", "medio", "alto"]
    buscar: bool = False
    dominios: list[str] = []
    max_busquedas: int = 0
    max_tokens_salida: int            # valores por tarea: 16 D-24
    plazo_s: float                    # tiempo total disponible para esta tarea, reintentos incluidos
    sin_cache: bool = False           # "Regenerar" lo pone en True
    etiqueta: SeccionIA | None = None # sección del informe (16 §2.5); entra en la caché y la telemetría

class Uso(BaseModel):
    entrada: int; salida: int; entrada_cacheada: int = 0; busquedas: int = 0

class RespuestaLLM(BaseModel):
    datos: dict[str, Any] | None      # validados contra el esquema
    texto: str | None
    uso: Uso
    fuentes: dict[str, str]           # {url: título}
    proveedor: str; modelo: str; nivel: Nivel
    latencia_ms: int; primer_token_ms: int | None
    intentos: int                     # suma de todos los destinos
    respaldo_de: str | None           # proveedor/modelo que falló antes, si hubo respaldo
    desde_cache: bool
    costo_usd: Decimal

class Fragmento(BaseModel):
    tipo: Literal["texto", "avance"]
    texto: str | None
    tokens_salida: int
    transcurrido_ms: int

class TipoError(StrEnum):
    LIMITE_RITMO = "limite_ritmo"        # 429 por minuto o por tokens: se reintenta tras la espera
    CUOTA_AGOTADA = "cuota_agotada"      # 429 por día, sin crédito, 402: no se reintenta; respaldo
    SOBRECARGA = "sobrecarga"            # 503, 529 (sobrecarga de Anthropic), "overloaded": espera y luego respaldo
    TRANSITORIO = "transitorio"          # 500, 502, 504, corte de red, tiempo agotado
    CLAVE = "clave"                      # 401, 403: no se reintenta; respaldo; aviso fuerte
    PEDIDO = "pedido"                    # 400, 404 (modelo inexistente), 413 (contexto): no se reintenta; respaldo
    RECHAZO = "rechazo"                  # el modelo se negó: ni reintento ni respaldo (no se "busca" otro que acepte)
    SALIDA_INVALIDA = "salida_invalida"  # no validó contra el esquema: un reintento con el error (06 §3)

class ErrorLLM(BaseModel):
    tipo: TipoError
    http_estado: int | None
    reintentar_en_s: float | None        # de Retry-After, RetryInfo o cabeceras de límite
    reinicio_cuota: datetime | None      # cuándo vuelve la cuota diaria, si se sabe
    mensaje_publico: str                 # en español, sin claves (filtro de 09 §9)

class ProveedorLLM(Protocol):            # uno por proveedor (adaptadores/ia/proveedores/)
    id: str
    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM: ...
    def transmitir(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> Iterator[Fragmento | RespuestaLLM]: ...
    def probar_conexion(self) -> ResultadoPrueba: ...            # health_check / test_connection: NO genera
    def listar_modelos(self) -> list[ModeloDisponible]: ...
    def capacidades(self, modelo: str) -> Capacidades: ...
    def clasificar_error(self, error: Exception) -> ErrorLLM: ...
    def limites_informados(self, respuesta_cruda: Any) -> LimitesInformados | None: ...   # cabeceras de cuota

class PasarelaIA(Protocol):              # lo único que usan los casos de uso
    def generar(self, pedido: PedidoLLM) -> RespuestaLLM: ...
    def transmitir(self, pedido: PedidoLLM) -> Iterator[Fragmento | RespuestaLLM]: ...
    def estado(self) -> list[EstadoProveedor]: ...
    def estimar(self, pedidos: list[PedidoLLM]) -> Estimacion: ...  # costo y tiempo según nivel y límites
    def probar(self, proveedor: str, generar: bool = False) -> ResultadoPrueba: ...
```

`PedidoLLM` y `RespuestaLLM` reemplazan a `PedidoIA` y `RespuestaIA` de `06` §3 (mismos campos más los nuevos).
Los errores de la pasarela nunca llevan la clave ni partes de ella.

- `RespuestaLLM`: con `esquema`, `datos` no nulo y `texto` nulo; sin esquema, al revés. Otra combinación es
  `SALIDA_INVALIDA`.
- Toda tarea usa `transmitir` si el modelo tiene `capacidades.transmision`; si no, `generar` (`16` D-22).
- Los tipos que se nombran arriba y no se definen acá (`ResultadoPrueba`, `ModeloDisponible`,
  `LimitesInformados`, `EstadoProveedor`, `Estimacion`, `ErrorIA` con sus intentos) y la tabla de traducción de
  errores de cada proveedor están en `16` §2.6.
- El puerto `PasarelaIA` lo crea E6 con un adaptador sobre el `proveedores.py` actual; E8a lo reemplaza por esta
  pasarela sin tocar los casos de uso (`16` D-21).

## 4. Configuración (`config/modelos_ia.py`)

Archivo de ejemplo `codigo/config/ia.json` (en git, sin claves) + `ia_usuario.json` de la persona en la carpeta de
datos (`10` §4), con la misma regla de superposición que el perfil. Reemplaza a `perfil.json → ia` (se migra
con copia, `03` §6).

```python
class Limites(BaseModel):
    rpm: int | None                      # pedidos por minuto; None = desconocido
    tpm: int | None                      # tokens por minuto
    rpd: int | None                      # pedidos por día
    concurrencia: int                    # pedidos simultáneos
    espaciado_min_s: float               # separación mínima entre pedidos
    reinicio_diario: ReinicioDiario | None   # {zona: "America/Los_Angeles", hora: "00:00"}; None = 24 h desde el primer pedido
    fuente: Procedencia | None           # página oficial de límites + fecha; None = valor de arranque

class Precios(BaseModel):
    entrada_usd_por_millon: Decimal
    salida_usd_por_millon: Decimal
    entrada_cacheada_usd_por_millon: Decimal | None
    busqueda_usd_por_mil: Decimal | None
    fuente: Procedencia

class ModeloConfig(BaseModel):
    id: str                              # nombre exacto del proveedor, elegido de listar_modelos()
    precios: dict[Nivel, Precios | None] # None en gratuito y local (costo 0)
    limites: dict[Nivel, Limites]
    capacidades: Capacidades | None      # None = se consulta al proveedor o se declara al implementar

class ProveedorConfig(BaseModel):
    activo: bool
    nivel: Nivel
    modelo_principal: str | None         # "razonamiento": análisis profundo
    modelo_economico: str | None         # "ejecución": tareas livianas y frecuentes
    url_base: str | None                 # solo openrouter (https) y local (127.0.0.1, ::1 o localhost)
    modelos: dict[str, ModeloConfig]

class PoliticaReintentos(BaseModel):
    max_intentos: int = 4                # por destino, incluido el primero
    base_s: float = 2.0
    tope_s: float = 60.0
    respetar_retry_after: bool = True
    max_espera_aceptada_s: float = 90.0  # si piden esperar más, se pasa al respaldo

class Cortacircuito(BaseModel):
    fallos_para_abrir: int = 3           # 429 o 503/529 seguidos en el mismo destino
    enfriamiento_s: float = 120.0

class Destino(BaseModel):
    proveedor: str
    modelo: Literal["principal", "economico"] | str = "principal"

class Ruta(BaseModel):
    destinos: list[Destino]              # orden: el preferido primero, después los respaldos
    requiere: list[str] = []             # capacidades: "busqueda_web", "salida_estructurada", ...

class ConfigIA(BaseModel):
    version_config: int
    proveedores: dict[Literal["gemini", "claude", "openai", "openrouter", "local"], ProveedorConfig]
    rutas: dict[TipoTarea, Ruta]
    respaldo_general: list[str]          # orden de proveedores para tareas sin ruta propia
    respaldo_puede_gastar: bool = False  # ¿un respaldo pago puede entrar cuando el preferido es gratuito?
    reintentos: PoliticaReintentos
    cortacircuito: Cortacircuito
    cache_ventana_s: int = 600
    tope_mensual_usd: Decimal            # 06 §8, para todos los proveedores juntos
    max_espera_turno_s: float = 90.0     # espera en el limitador antes de probar el respaldo
```

**Validaciones obligatorias** (con mensaje en español): cada ruta tiene al menos un destino activo; un destino
"economico" exige `modelo_economico`; `url_base` de `local` solo en la máquina (`127.0.0.1`, `::1`,
`localhost`); `url_base` de `openrouter` solo `https://`; ningún campo acepta una clave.

**Ningún límite ni precio se escribe de memoria.** Los valores salen de la página oficial de límites y precios
de cada proveedor (con `fuente`) o quedan en `None`. Con `None`, el limitador usa **valores de arranque**
prudentes por nivel (abajo), lo dice en la interfaz ("Límites sin verificar: valores prudentes") y se ajusta
con lo que informe el proveedor (§6.3).

| Valor de arranque | `free_tier` | `paid_tier` | `local` |
|---|---|---|---|
| Concurrencia | 1 | 4 | 1 |
| Espaciado mínimo | 60 ÷ rpm × 1,1 si se conoce rpm; si no, 6 s | 0 s | 0 s |
| Uso del modelo principal en tareas livianas | No | Sí | Sí |

**Modelos.** Los nombres no se escriben de memoria (`06` §7). La interfaz los elige de `listar_modelos()`. Los
configurados hoy (`claude-opus-5-5`, `gpt-6.2-sol`, `gemini-4-hydrogen`) siguen como modelos principales salvo
pedido de la persona. El modelo económico empieza vacío y la persona lo elige (por ejemplo, la variante
"Flash" de Gemini, "Haiku" de Claude o la "mini" de OpenAI que liste cada proveedor).

**Enrutamiento por defecto.**

| Tareas | Destino preferido | Por qué |
|---|---|---|
| Analistas (con búsqueda), estratega, revisor de riesgo, redactor, verificador, explicar planes | Proveedor elegido · modelo principal | Calidad primero (`01` §6) |
| Reparar salida, resumen corto, prueba | Proveedor elegido · modelo económico (si no hay, el principal) | Tareas mecánicas y frecuentes |

- Pasar una tarea de análisis profundo al modelo económico lo decide la persona en Sistema → IA → Rutas. La
  interfaz avisa "Puede bajar la calidad del análisis" y ofrece medirlo con la evaluación de `14` §5.
- Una tarea con `requiere: ["busqueda_web"]` solo va a destinos con esa capacidad. Si ninguno la tiene, el
  analista trabaja **sin búsqueda** y su sección lo dice ("Sin noticias del día: el proveedor de respaldo no
  busca en la web").

## 5. Enrutamiento y respaldo

Para cada pedido, el enrutador arma la lista de **candidatos** a partir de la ruta de la tarea (o
`respaldo_general`) y descarta, en este orden, los destinos:

1. inactivos, sin clave o con la clave rechazada;
2. sin las capacidades que la tarea requiere;
3. con el cortacircuito abierto (§7.3);
4. con la cuota diaria agotada según el contador local (§6.2): **no se llama para recibir un `429` seguro**;
5. pagos, si el preferido era gratuito y `respaldo_puede_gastar` es falso;
6. pagos sin precio con fuente (el tope no se podría controlar; estado `sin_precio`, `16` D-25), o cuyo costo
   estimado haría pasar el tope mensual (`06` §8).

Después prueba los candidatos en orden con el algoritmo del §7.2. Cada respaldo queda a la vista: en el
registro de Actividad ("Gemini (gratuito) llegó a su límite por día — sigue con Claude"), en la telemetría
(`respaldo_de`) y en el pie de la sección del informe ("Redactado por Claude, como respaldo de Gemini").

**Respaldo durante la transmisión:** solo antes del primer fragmento. Si un proveedor falla con la respuesta
a medias, la tarea falla (se puede reintentar): nunca se mezcla texto de dos modelos.

Si no queda ningún candidato, la tarea termina con `ErrorIA("sin_destino")` y el detalle de cada intento. La
sección del informe queda "No se pudo generar" con el motivo y "Reintentar sección"; **el informe y la app
siguen funcionando** (`01` §4.2, regla 8).

## 6. Limitador

### 6.1 Por qué y qué limita

En el nivel gratuito, los pedidos por minuto y por día son muy pocos y los modelos más grandes pueden tener
cuota casi nula. Pasarse devuelve `429` (o `503` cuando el servicio está saturado). El limitador evita
mandar pedidos que se sabe que van a fallar y reparte los que quedan.

Un limitador por **(proveedor, huella de la clave, modelo)** —los proveedores cuentan la cuota por modelo
dentro de cada cuenta— más un semáforo de concurrencia por proveedor:

| Mecanismo | Cómo |
|---|---|
| Pedidos por minuto | Cubo de fichas: capacidad `rpm`, recarga `rpm/60` por segundo |
| Tokens por minuto | Cubo de fichas de tokens: se descuenta una estimación antes (caracteres ÷ 4 + `max_tokens_salida`) y se corrige con el uso real |
| Pedidos por día | Contador persistente en la tabla `cuota_ia` (no se pierde al cerrar la app); se reinicia según `reinicio_diario` |
| Concurrencia | Semáforo con `concurrencia` lugares |
| Espaciado mínimo | Tiempo desde el pedido anterior ≥ `espaciado_min_s` |

La huella de la clave es `sha256(clave)[:12]`; la clave nunca se guarda ni se registra. Las claves de variables
de entorno se resumen igual; Claude con la sesión de `ant` usa la huella fija `sesion_ant`.

El limitador es uno por proceso y lo comparten los hilos del carril `ia` y la API ("Probar conexión"): cada cubo
con su cerrojo; la cuota diaria se suma con una sola sentencia (`INSERT … ON CONFLICT DO UPDATE`) en la conexión
del hilo (`16` D-15).

### 6.2 Esperar o pasar al respaldo

- Si el turno llega antes de `max_espera_turno_s` (y antes del plazo de la tarea), el pedido espera y emite el
  evento "Esperando turno en Gemini (nivel gratuito): 12 s" (`14` §4).
- Si no, pasa al siguiente candidato sin llamar.
- Al 80% de la cuota diaria, aviso: "Te quedan 4 pedidos de Gemini por hoy". Al 100%, el destino queda
  "Cuota diaria agotada hasta las 04:00" (hora de Buenos Aires) y no se le manda nada.

### 6.3 Aprender de lo que informa el proveedor

Si el proveedor devuelve cabeceras o detalles de cuota (pedidos o tokens restantes, momento de reinicio,
`Retry-After`, el detalle de reintento de un `429` de Gemini), el adaptador los traduce a `LimitesInformados` y
el limitador ajusta sus cubos. Qué informa cada proveedor y cómo se lee desde su SDK se verifica en la
documentación oficial al implementar (cada adaptador con su prueba sobre formas grabadas).

## 7. Errores, reintentos y cortacircuito

### 7.1 Clasificación

Cada adaptador traduce los errores de su SDK a `ErrorLLM` (tabla del §3). Casos que hay que distinguir con
cuidado, con pruebas sobre las formas de error de la documentación oficial:

- **`429` por ritmo** (por minuto o por tokens) vs **`429` por cuota agotada** (por día, sin crédito, nivel
  gratuito sin acceso a ese modelo): el primero se reintenta, el segundo no. Si no se puede distinguir, se
  trata como ritmo; tres `429` seguidos después de esperar lo indicado se tratan como cuota agotada por
  `enfriamiento_s`.
- **`503`** y **`529`** (sobrecarga de Anthropic) son sobrecarga, no culpa de la clave.
- **`402`** (sin crédito, OpenRouter) es cuota agotada.
- **Proveedor local apagado** (conexión rechazada en `url_base`): `TRANSITORIO` con tiempo de conexión de 2 s;
  después de un fallo, el estado pasa a "Sin conexión con el modelo local" sin reintentar en ese pedido.

### 7.2 Algoritmo por pedido

```text
para cada destino de los candidatos (§5):
    intentos = 0
    mientras intentos < max_intentos y queda plazo:
        esperar turno en el limitador (o pasar al siguiente destino, §6.2)
        intentos += 1
        llamar con límite de tiempo (primer fragmento: 30 s; total: lo que quede del plazo)
        si funciona: registrar, actualizar cortacircuito y limitador, devolver
        error = clasificar_error(...)
        registrar el intento (telemetría + evento de Actividad)
        según error.tipo:
            LIMITE_RITMO, SOBRECARGA, TRANSITORIO:
                espera = error.reintentar_en_s si existe (respetar_retry_after),
                         si no, azar(0, min(tope_s, base_s × 2^(intentos-1)))      # jitter completo
                si espera > max_espera_aceptada_s o supera el plazo: pasar al siguiente destino
                esperar (cancelable) y seguir
            CUOTA_AGOTADA: marcar el destino agotado hasta error.reinicio_cuota (o enfriamiento); siguiente destino
            CLAVE: marcar la clave como rechazada; siguiente destino
            PEDIDO: siguiente destino
            SALIDA_INVALIDA: si es el primer caso en este destino, reintentar una vez con el error de validación;
                             si no, siguiente destino
            RECHAZO: terminar la tarea sin respaldo
    actualizar el cortacircuito del destino
si no hubo éxito: ErrorIA("sin_destino", intentos=[...])
```

- Las esperas usan el puerto `Reloj` (`dormir` cancelable): las pruebas no esperan de verdad y "Cancelar"
  corta una espera en curso.
- Los pedidos a la IA no tienen efectos externos: reintentar es seguro. El costo de los intentos fallidos que
  consumieron tokens se suma igual.

### 7.3 Cortacircuito por destino

- **Cerrado**: funciona normal.
- **Abierto**: después de `fallos_para_abrir` errores seguidos de ritmo o sobrecarga. Durante
  `enfriamiento_s` no se le manda nada y se usa el respaldo. Estado visible: "Gemini saturado — usando Claude".
- **Semiabierto**: pasado el enfriamiento, deja pasar **un** pedido real. Si funciona, se cierra; si no, vuelve
  a abrirse con el doble de enfriamiento (tope: 30 min).

## 8. Caché y deduplicación

- **Clave**: `sha256` de tarea + mensajes normalizados + esquema + herramienta + modelo lógico (principal o
  económico) + parámetros + versión de los textos de sistema. No incluye el proveedor: una respuesta válida
  sirve aunque la haya dado el respaldo.
- **Deduplicación en vuelo**: si llega un pedido idéntico a uno que está corriendo, espera ese resultado (no se
  llama dos veces).
- **Ventana**: una respuesta válida se reutiliza durante `cache_ventana_s` (10 min por defecto). Se guarda en
  memoria y en la tabla `cache_ia` (así sobrevive a reabrir la app). Se descartan las entradas vencidas al
  arrancar.
- `sin_cache=True` ("Regenerar") la saltea. Las respuestas con error nunca se guardan.
- Lo que se guarda es lo que ya salió hacia el proveedor (datos minimizados, `06` §5): nada personal ni
  secretos.
- La reutilización de un análisis completo cuando los datos no cambiaron es otra capa, en `14` §5.

## 9. Telemetría y estado visible

### 9.1 Registro por intento (`llamadas_ia`, migración 8)

Una fila por intento: momento, trabajo, tarea, proveedor, modelo, nivel, estado (`ok` o `error`), tipo de error,
estado HTTP, número de intento, `respaldo_de`, `desde_cache`, latencia, tiempo al primer fragmento, tokens de
entrada, de salida y cacheados, búsquedas, costo. **Sin contenido de pedidos ni respuestas, sin claves.**

Agregados por proveedor y modelo (últimas 24 h y 30 días): pedidos, tasa de éxito, latencia p50 y p95,
cantidad de `429`, de `503`/`529` y de respaldos, tokens, costo, y cuota diaria usada contra `rpd`.

### 9.2 Estados por proveedor (`EstadoProveedor`)

| Estado | Texto en la interfaz | Cuándo |
|---|---|---|
| `listo` | Listo | Clave válida, sin problemas recientes |
| `sin_clave` | Falta la clave | — |
| `clave_rechazada` | La clave fue rechazada | `401`/`403` |
| `limitado` | Límite por minuto: sigue en 20 s | Esperando turno o `Retry-After` |
| `saturado` | Saturado — usando respaldo | Cortacircuito abierto |
| `cuota_agotada` | Cuota del día agotada hasta las 04:00 — usando respaldo | `rpd` alcanzado o `429` de cuota |
| `sin_conexion` | Sin conexión (¿está abierto Ollama?) | Local apagado o sin red |
| `sin_precio` | Falta el precio del modelo: no se puede controlar el tope | Nivel pago sin `Precios` con fuente |
| `no_instalado` | Falta instalar el paquete del proveedor | El SDK no se pudo importar |
| `desactivado` | Desactivado | `activo = false` |

- El estado se muestra con ícono y texto (nunca solo color) en Sistema → IA, en el panel Generar informe, en la
  tarjeta de progreso y en Actividad.
- Un aviso emergente **por episodio** (no por pedido): "Gemini (gratuito) se quedó sin cuota por hoy. El
  análisis sigue con Claude." Nada de esto bloquea la app: el cálculo determinista nunca depende de la IA.

## 10. Prueba de conexión liviana

- **"Probar conexión"** (`probar_conexion`): pide el **listado de modelos** del proveedor. No genera texto ni
  usa cuota de generación (verificarlo en la documentación de cada proveedor al implementar). Devuelve: si la
  clave sirve, los modelos de texto disponibles y si los configurados existen. Máximo una prueba cada 10 s por
  proveedor.
- **"Probar generación"** (aparte, a pedido): un pedido mínimo (`max_tokens_salida = 1`, sin búsqueda) al modelo
  económico (o al principal si no hay). La interfaz avisa antes: "Usa 1 pedido de tu cuota". Cuenta en la
  telemetría y en el contador diario.
- Nunca se prueba generación al abrir la app ni en segundo plano.
- El nivel (gratuito o pago) **lo declara la persona**: en general no se puede consultar por la API. Si los
  errores muestran una cuota diaria muy baja con un nivel "pago", la interfaz sugiere revisarlo.

## 11. Claves

- Cada clave se guarda **cifrada con DPAPI** para el usuario de Windows. En la versión 3, ese almacén es el
  Administrador de credenciales de Windows (que cifra con DPAPI) a través de `keyring`, servicio `Inversor`,
  nombres `ia.gemini`, `ia.claude`, `ia.openai`, `ia.openrouter` (ADR-010, `09` §7). El modelo local no usa
  clave.
- Hasta E8a, las claves siguen en la bóveda DPAPI actual (`secretos/ia.bin`); E8a las migra (`09` §7.2).
- Orden de búsqueda y caso especial de Claude (`ant auth login`, `ANTHROPIC_AUTH_TOKEN`): `06` §7.1. Para
  OpenRouter, además, la variable `OPENROUTER_API_KEY`.
- Nunca en archivos de configuración, en el registro, en la telemetría, en la interfaz ni en pedidos a la IA.

## 12. Privacidad según proveedor y nivel

- `06` §5 se cumple igual con todos: solo datos de mercado y porcentajes salen de la computadora.
- **Nivel gratuito de Gemini**: según los términos de Google para servicios no pagos, lo enviado puede usarse
  para mejorar sus productos (el agente verifica los términos vigentes). La interfaz lo dice junto al selector
  de nivel. Decide la persona.
- **OpenRouter**: reenvía a terceros. La interfaz recomienda activar en la cuenta de OpenRouter la opción que
  excluye a los proveedores que entrenan con los datos (el agente verifica cómo se llama hoy). Cabeceras
  opcionales de atribución: solo el nombre genérico "Inversor", nunca datos de la persona.
- **Local**: nada sale de la computadora; `url_base` solo de la máquina.

## 13. Pruebas

Con `simulado.py` (latencias, secuencias de errores y cabeceras programables) y un reloj falso:

| Prueba | Qué verifica |
|---|---|
| Propiedad del limitador | En ninguna ventana de 60 s se superan `rpm` ni `tpm`; nunca se supera la concurrencia |
| Propiedad de las esperas | Cada espera está entre 0 y `tope_s`; `Retry-After` se respeta si es ≤ `max_espera_aceptada_s` |
| Gratuito saturado | Tres `429` de ritmo en Gemini → cortacircuito abierto → la tarea termina con Claude; estado `saturado`; un solo aviso |
| Cuota diaria | Con `rpd` alcanzado, el pedido siguiente va directo al respaldo **sin llamar** a Gemini |
| Todo caído | Sin candidatos → secciones "No se pudo generar", informe determinista completo |
| Rechazo | Sin reintento ni respaldo |
| Transmisión | Un error a mitad de transmisión no pasa al respaldo; antes del primer fragmento, sí |
| Deduplicación | Dos pedidos idénticos simultáneos → una sola llamada |
| Ventana de caché | Reutiliza dentro de la ventana; llama de nuevo después; `sin_cache` la saltea |
| Tope de gasto | Un respaldo pago que pasaría el tope no se usa |
| Gratuito → pago | Con `respaldo_puede_gastar = false`, no se pasa a un pago |
| Local apagado | `sin_conexion` en ≤ 2 s; no frena a los demás |
| SDK sin reintentos | Cada cliente se crea con los reintentos internos apagados |
| Prueba liviana | `probar_conexion` no hace ningún pedido de generación |
| Telemetría | Ninguna fila contiene texto de pedidos, respuestas ni claves |
| Validación de configuración | `url_base` local fuera de la máquina, `http://` en OpenRouter, ruta sin destinos → error claro |
| Minimización | `06` §5 con los cinco proveedores |

Las llamadas reales solo las hace la persona o el agente con su permiso escrito (`06` §9).

## 14. Tareas de implementación (E8a)

Cada tarea, de 2 a 15 minutos, con su prueba primero:

1. Tipos y protocolos del §3 en `aplicacion/puertos.py` (sin lógica). Prueba: los modelos rechazan campos de más.
2. `config/modelos_ia.py` con las validaciones del §4. Pruebas con configuraciones válidas e inválidas.
3. `codigo/config/ia.json` de ejemplo (límites y precios en `null` o con fuente) y migración desde
   `perfil.json → ia` con copia del anterior. Prueba de migración.
4. Migración 8: columnas nuevas de `llamadas_ia` y tablas `cuota_ia` y `cache_ia` (`03` §7.2). Prueba de
   migración con datos.
5. `limitador.py`: cubo de pedidos por minuto. Propiedad de la ventana de 60 s.
6. Cubo de tokens por minuto con estimación previa y corrección posterior.
7. Contador diario persistente con reinicio configurable.
8. Concurrencia y espaciado mínimo por nivel, con valores de arranque.
9. `errores.py`: `TipoError`, `ErrorLLM` y clasificación común de estados HTTP.
10. `reintentos.py`: espera exponencial con jitter completo y `Retry-After` con tope, sobre el reloj falso.
11. `circuito.py`: cerrado, abierto y semiabierto, con enfriamiento creciente.
12. `enrutador.py`: candidatos y filtros del §5, en orden.
13. `pasarela.generar`: algoritmo del §7.2 con telemetría. Escenarios gratuito saturado, cuota diaria, todo
    caído, rechazo, tope de gasto y gratuito → pago.
14. `cache.py`: deduplicación en vuelo y ventana (memoria + `cache_ia`).
15. `pasarela.transmitir`: fragmentos, eventos de avance y respaldo solo antes del primer fragmento.
16. `telemetria.py`: filas por intento y agregados del §9.1.
17. `pasarela.estado()` con la tabla del §9.2.
18. Adaptador Gemini (`google-genai`): generar, transmitir, probar, listar, capacidades, clasificar (incluido
    el detalle de reintento de sus `429`), cabeceras o detalles de cuota.
19. Adaptador Claude (`anthropic`): lo mismo, con `529` y las credenciales de `06` §7.1 (huella de cuota
    `sesion_ant` cuando no hay clave, `16` D-29). El respaldo del lado del servidor que usa hoy `proveedores.py`
    (`BETA_RESPALDO`) queda **apagado**: el respaldo lo hace solo la pasarela y la telemetría registra el modelo
    exacto (`16` D-28).
20. Adaptador OpenAI (`openai`, Responses, `store: false`).
21. Adaptador OpenRouter (`openai` con `url_base`), incluido `402`.
22. Adaptador local (Ollama y LM Studio), solo `127.0.0.1`.
23. `aplicacion/ia.py` usa solo `PasarelaIA`. Borrar los envíos HTTP propios y `ESPERAS = (5, 20, 45)` de
    `proveedores.py` cuando todo lo anterior pase.
24. API (`03` §9.2): `GET /api/v1/ia` ampliado, `PUT /api/v1/ia/proveedores/{id}`,
    `GET /api/v1/ia/proveedores/{id}/modelos`, `POST /api/v1/ia/claves/{id}/prueba` (liviana),
    `POST /api/v1/ia/proveedores/{id}/prueba-generacion`, `PUT /api/v1/ia/rutas`, `GET /api/v1/ia/telemetria`.
25. Interfaz actual (hasta E10): en el panel de IA, nivel, modelo económico, estado por proveedor y "Probar
    conexión" liviana, con todos los textos escapados (`esc`). La versión final se diseña en `08` §7.12.
26. Pruebas de seguridad y privacidad del §13 (minimización con los cinco proveedores, claves fuera del
    registro y de la telemetría, `url_base` validada).
27. `ESTADO.md` y, si algo cambió respecto de este documento, ADR nuevo.

## 15. Criterios de aceptación de la pasarela

- [ ] Todas las pruebas del §13 pasan.
- [ ] Ningún pedido llega a un proveedor sin pasar por el limitador (prueba que reemplaza los clientes y cuenta
      las llamadas).
- [ ] Con un nivel gratuito simulado de 5 pedidos por minuto, una corrida completa con IA simulada termina sin
      ningún `429` provocado por la propia app.
- [ ] Con el proveedor preferido devolviendo `429` de cuota, el análisis termina con el respaldo y la interfaz
      muestra el estado y el aviso una sola vez.
- [ ] "Probar conexión" no gasta cuota de generación (verificado contra la documentación de cada proveedor y
      con el cliente simulado).
- [ ] La telemetría de Sistema → IA muestra pedidos, éxito, latencia, `429` y `503`/`529` por proveedor y modelo.
