# RFC-017: Estimación de Tiempo y Progreso en Vivo para Análisis con IA

- **Estado:** Propuesto — Pendiente de revisión y aprobación
- **Fecha:** 2026-12-16
- **Alcance:** Dominio puro de estimación, telemetría histórica de inferencias en SQLite, eventos SSE granulares, endpoint pre-corrida y experiencia de progreso en `PanelGenerarInforme` / `TarjetaProgreso`
- **Afecta a:** `codigo/inversor/dominio/`, `codigo/inversor/adaptadores/base/`, `codigo/inversor/aplicacion/`, `codigo/inversor/api/`, `interfaz/src/`
- **Restricciones:** Sin nuevas dependencias externas (`13_estado_del_arte/03_backend.md` §2 y `07_frontend.md` §2), compatibilidad con `lint-imports` (6 contratos) y regla estricta de procedencia ("calibrado en tu equipo" vs. "estimación inicial por perfil")

---

## 1. Resumen ejecutivo y diagnóstico empírico

### 1.1. ¿Es esperable que `local/qwen3:14b` tarde varios minutos?

**Sí, es completamente esperable para una primera corrida completa en local.** Con base en los registros técnicos reales medidos en el equipo sobre la corrida `#8` (`D:\trading\dist\Inversor\logs\inversor.log`, `16/12/2026 22:27–22:32`):

| Métrica observada (`local/qwen3:14b`) | Valor medido | Observación |
|---|---:|---|
| Throughput efectivo de salida | **~55–60 tok/s** | p. ej. `lector_noticias`: `1893 tok` en `33,2 s` (`57 tok/s`), `867 tok` en `15,0 s` (`58 tok/s`), `1234 tok` en `27,4 s` (`45 tok/s`), `1664 tok` en `29,0 s` (`57 tok/s`), `1548 tok` en `28,1 s` (`55 tok/s`) |
| `explicar_planes` | **27,9 s** (`3041 / 1196 tok`) | Primera llamada; incluye carga o calentamiento inicial en VRAM |
| Promedio por llamada de `lector_noticias` | **~24,8 s** (rango `15,0–33,2 s`) | 1 llamada por eje macroeconómico activo sin caché |
| Único fallo observado (`AR-ACT`) | **90,02 s** (timeout) | Cortado justo en el límite de `90 s` cuando el bloque `<think>` + JSON superó ese umbral |
| Carga total de ejes del Observatorio (corrida `#8`) | **17 ejes**, `71` documentos en dossier (`198` totales) | En primera corrida todos los ejes se leen sin caché |

El motivo estructural del tiempo total se explica por tres factores combinados:

1. **Secuencialidad intencional en modo local (`max_workers = 1`):** Ollama en una GPU doméstica (10–16 GB VRAM) serializa los turnos en VRAM y sufre contención severa de contexto si se lanzan 4–6 pedidos paralelos. Por diseño, en modo `local` las llamadas se ejecutan de a una por vez.
2. **Cantidad de llamadas en primera corrida (~20–24 inferencias):**
   - `1` llamada para `explicar_planes`
   - Hasta `17` llamadas para `lector_noticias` (1 por cada eje con documentos en el dossier del Observatorio)
   - `1` llamada para sintetizar la visión del Observatorio
   - `4` analistas especializados (`analista_argentina`, `analista_mundo`, `analista_acciones`, `analista_renta_fija`)
   - Llamadas finales de síntesis / resumen, costos, propuesta y vigilancia según disponibilidad del pipeline
3. **Costo oculto de modelos razonadores (`qwen3`, `deepseek-r1`):** Estos modelos emiten un bloque interno `<think>...</think>` antes del JSON estructurado, consumiendo entre **800 y 1900 tokens de salida** por paso (~15–35 s cada uno a ~55 tok/s).

**Resultado:**
- **Primera corrida (caché fría):** $22 \times 25\text{ s} \approx 9\text{ min}$ (banda real esperada: **8–12 minutos**).
- **Corridas siguientes en la misma semana/día (caché caliente del Observatorio por huella):** si los 17 ejes ya están cacheados en SQLite, quedan ~6–8 llamadas ($\approx$ **2,5–4 minutos**).

### 1.2. El problema real de UX: incertidumbre visual (`Último movimiento: hace 224 s`)

En la captura de la corrida `#8`, mientras el backend trabajaba normalmente y completaba un lector cada ~25 segundos, la tarjeta flotante [`TarjetaProgreso`](file:///d:/trading/interfaz/src/dominio/TarjetaProgreso.tsx) mostraba:

- `0 de 8` en el encabezado
- Barra de progreso fija en `0%`
- `Último movimiento: hace 224 s` en amarillo (disparando falsa sensación de cuelgue)
- `IA: 1/7 secciones`

Esto ocurre por dos desfasajes de diseño en el flujo actual:

1. **Los lectores del Observatorio (`lector_noticias` × hasta 17 ejes) no emiten avance granular hacia el bus SSE que alimenta el porcentaje ni el contador visible de `TarjetaProgreso`**, dejando la barra clavada durante los minutos más largos del proceso.
2. **No existe una estimación pre-corrida ni un ETA dinámico** que le anticipe a la persona *"Esto va a tardar aprox. 7–11 min en tu GPU con `qwen3:14b` porque hay 17 ejes nuevos del Observatorio"* y que vaya recalibrando la ventana restante a medida que cada paso termina.

---

## 2. Principios de diseño, objetivos y no-objetivos

### 2.1. Objetivos

1. **Expectativa realista antes de arrancar:** Mostrar en el modal/panel de generación (`PanelGenerarInforme`) una banda estimada (`P50–P85`, p. ej. `7–10 min`) antes de apretar *Generar*, discriminando el impacto de descargar/analizar ejes nuevos del Observatorio vs. usar caché.
2. **ETA vivo y progreso granular sin saltos bruscos:** Que `TarjetaProgreso` avance suavemente a lo largo de los ~20–24 sub-pasos reales (incluidos los lectores del Observatorio) y muestre un tiempo restante honesto con latidos frecuentes (`< 15 s`).
3. **Calibración automática por equipo:** Aprender del hardware real del usuario guardando la telemetría de cada inferencia ejecutada (`duracion_ms`, `tokens_entrada`, `tokens_salida`) sin enviar jamás datos personales ni prompts fuera de la máquina.
4. **Transparencia de procedencia (regla central de Inversor):** Toda estimación debe indicar explícitamente su fuente:
   - *Estimación inicial por perfil de hardware* (cuando no hay corridas previas con ese modelo)
   - *Calibrado con N ejecuciones en tu equipo* (cuando ya existe historial en SQLite)

### 2.2. No-objetivos (fuera de alcance)

- No hacer benchmarks sintéticos pesados al abrir la app ni disparar llamadas ocultas a APIs de IA pagas (viola las reglas del repositorio).
- No prometer un reloj exacto al segundo ("faltan 04:13"): los LLMs locales tienen varianza por longitud de noticia y longitud de `<think>`; siempre se expresa en **banda (`P50–P85`)** o rango redondeado.
- No calcular costos o estimaciones en la interfaz React: todo cálculo vive en el dominio Python (`16_auditoria_y_contratos.md`).
- No agregar dependencias nuevas en Python ni en npm.

---

## 3. Modelo matemático de estimación (3 fases)

El estimador opera en tres etapas complementarias: **inventario exacto del trabajo**, **prior de hardware + calibración histórica** y **recalibración en vivo intra-corrida**.

### 3.1. Fase A — Inventario exacto pre-corrida (`PlanEjecucionIA`)

Antes de iniciar (tanto en la vista previa del modal como al arrancar el trabajo), el sistema conoce exactamente qué pasos son necesarios consultando la base local sin ejecutar ninguna inferencia:

Sea $K$ el conjunto de tareas pendientes para `(corrida_id, proveedor, modelo, forzar)`:

- `n_planes` $\in \{0, 1\}$ (`explicar_planes`).
- `n_lectores` $\in [0, 17]$: cantidad de ejes del dossier que **no** tienen resultado válido cacheado en SQLite para su huella de documentos actual (y `n_lectores_cacheados` para informar al usuario cuánto ahorra la caché).
- `n_vision` $\in \{0, 1\}$: síntesis del Observatorio (0 si no hay documentos ni hechos y `no_disponible` ya está cacheado).
- `n_analistas` $\in [0, 4]$ (`analista_argentina`, `analista_mundo`, `analista_acciones`, `analista_renta_fija`), descontando analistas reutilizables si `reutilizar_analistas=True`.
- `n_sintesis_final`: cantidad de secciones finales activas (resumen, panorama Argentina/mundo, qué vigilar, costos, propuesta).

Para cada paso $i \in K$, se estima la carga de tokens:

$$\hat{T}_{\text{in}, i} = \text{base\_prompt}(\text{tarea}_i) + \alpha_{\text{ctx}} \cdot \text{bytes\_contexto}_i$$

$$\hat{T}_{\text{out}, i} = \mu_{\text{out}}(\text{tarea}_i) \cdot f_{\text{think}}(\text{familia\_modelo})$$

donde $f_{\text{think}}$ refleja la sobrecarga observada de razonamiento previo al JSON:
- Modelos sin bloque `<think>` explícito (p. ej. `gemma3:12b`, Gemini Flash, Claude Sonnet): $f_{\text{think}} = 1{,}0$.
- Modelos razonadores (`qwen3:*`, `deepseek-r1:*`): $f_{\text{think}} = 1{,}65$ para tareas analíticas y de lectura (`explicar_planes`, `lector_noticias`, `analista_*`), calibrable luego con los datos reales del equipo.

Y el factor de paralelismo efectivo $W$ es:
- `W = 1` cuando `proveedor == "local"` (ejecución secuencial en Ollama).
- `W = min(max_workers_config, n_paralelizable)` para proveedores en la nube (hoy `4` en `analista_*` y lectores).

### 3.2. Fase B — Prior de hardware + calibración histórica (EWMA)

Cada combinación $(\text{proveedor}, \text{modelo}, \text{perfil\_hw})$ tiene una velocidad efectiva de prefill ($v_{\text{in}}$, tok/s), generación ($v_{\text{out}}$, tok/s) y overhead fijo por llamada ($o_0$, en ms: serialización, red/IPC localhost, parsing).

#### 1) Priors iniciales conservadores por perfil (`local_gestor.py`)

Cuando el usuario aún no corrió un modelo en su máquina (`n_muestras == 0`), se parte de priors diferenciados según el perfil detectado por `local_gestor.py`:

| Perfil / Proveedor | Ejemplos de modelo | $v_{\text{out}}$ prior (P50 / P85) | $v_{\text{in}}$ prior | $o_0$ por llamada | Factor incertidumbre $(k_{85})$ |
|---|---|---:|---:|---:|---:|
| `local` / `gpu_alta` ($\ge$ 10 GB VRAM) | `qwen3:14b`, `gemma3:12b`, `deepseek-r1:14b` | `52 / 38 tok/s` | `600 tok/s` | `400 ms` | `1,35` |
| `local` / `gpu_media` (6–8 GB VRAM) | `qwen3:8b`, etc. | `45 / 30 tok/s` | `450 tok/s` | `450 ms` | `1,40` |
| `local` / `cpu_16gb` (sin GPU dedicada) | Modelos livianos cuantizados | `11 / 7 tok/s` | `80 tok/s` | `600 ms` | `1,55` |
| Nube (`gemini`, `claude`, `openai`, `openrouter`) | Flash / Sonnet / GPT | `80 / 50 tok/s` | `2500 tok/s` | `900 ms` | `1,45` |

> **Nota sobre calibración real:** Los priors de `gpu_alta` (`52 tok/s`) coinciden con la corrida `#8` medida en tu equipo (`45–58 tok/s` con `qwen3:14b`).

#### 2) Combinación bayesiana / EWMA con historial del equipo

Cada llamada terminada en `PasarelaIA` guarda en SQLite `(proveedor, modelo, perfil_hw, tarea, duracion_ms, tokens_entrada, tokens_salida, es_primer_turno_sesion)`.

Para un modelo con $N \ge 1$ muestras válidas (excluyendo timeouts y excluyendo el *cold start* del primer turno para el cálculo de $v_{\text{out}}$):

- Sea $\hat{v}_{\text{out}, \text{hist}}$ la media móvil exponencial (EWMA, $\alpha = 0{,}30$) de los últimos 30 registros exitosos de `tokens_salida / (duracion_ms / 1000)`.
- Peso de la experiencia local:

$$w = \frac{N}{N + N_0}, \qquad N_0 = 5$$

- Velocidad combinada:

$$v_{\text{out}}^{\star} = w \cdot \hat{v}_{\text{out}, \text{hist}} + (1 - w) \cdot v_{\text{out}, \text{prior}}$$

Con 5 llamadas exitosas ($N=5$), el sistema ya confía al 50% en la velocidad real de tu máquina; luego de 1 corrida completa ($N \ge 20$), confía $>80\%$ en tu hardware real y reduce el multiplicador de banda $k_{85}$ desde `1,35–1,55` hacia `1,20` (o el percentil 85 empírico de las desviaciones observadas en el equipo).

#### 3) Duración base estimada

Para un plan de trabajo con partes secuenciales ($S_{\text{seq}}$) y bloques paralelos por etapa ($B \in \text{Etapas}$ con concurrencia $W_B$):

$$\hat{t}_i = o_0 + \frac{\hat{T}_{\text{in}, i}}{v_{\text{in}}^{\star}} + \frac{\hat{T}_{\text{out}, i}}{v_{\text{out}}^{\star}}$$

$$\text{P50}_{\text{total}} = t_{\text{cold\_start}} + \sum_{i \in S_{\text{seq}}} \hat{t}_i + \sum_{B} \frac{\sum_{i \in B} \hat{t}_i}{W_B}$$

$$\text{P85}_{\text{total}} = k_{\text{banda}}(N) \cdot \text{P50}_{\text{total}}$$

donde $t_{\text{cold\_start}}$ vale `6.000 ms` para proveedor `local` si el modelo no tuvo actividad en los últimos 4 minutos (tiempo aproximado de Ollama cargando ~9 GB de pesos en VRAM), y `0 ms` si ya está caliente o es nube.

### 3.3. Fase C — Recalibración en vivo intra-corrida y reglas de UX

Durante la corrida, cada vez que un paso $i$ termina (o falla/se reintenta):

1. Se descuenta su peso estimado del trabajo pendiente y se actualiza una velocidad instantánea observada de la corrida $v_{\text{corrida}}$ (ignorando el paso 1 si incluyó *cold start* para no sesgar al alza todo el resto de la barra).
2. El tiempo restante se calcula sobre el **trabajo remanente real**:

$$T_{\text{rest, P50}} = \sum_{j \in K_{\text{pendiente}}} \hat{t}_j\big(v_{\text{corrida}}, v^{\star}\big) \;/\; W_j$$

$$T_{\text{rest, P85}} = k_{\text{vivo}} \cdot T_{\text{rest, P50}}$$

3. **Reglas anti-parpadeo para mostrar en `TarjetaProgreso` (histeresis de UX):**
   - **Nunca mostrar segundos exactos cuando falta mucho:** si $T_{\text{rest, P50}} > 120\text{ s}$, mostrar rango en minutos enteros (p. ej. `~6–8 min restantes`).
   - **Zona media ($30\text{–}120\text{ s}$):** mostrar en pasos de 15 s o minutos/medios (p. ej. `~1–2 min restantes` o `~45 s`).
   - **Tramo final ($< 30\text{ s}$):** mostrar `Casi listo (~15 s)` / `Cerrando síntesis...`.
   - **Progreso ponderado por peso estimado (no por pasos crudos):** en lugar de `0 de 8`, cada paso pesa según su $\hat{t}_i / \sum \hat{t}$ (`peso_acumulado`), de modo que los 17 lectores del Observatorio mueven la barra del **5% al 65%** de manera continua y predecible.
   - **Manejo honesto de desvíos:** si una corrida demora más que su `P85` original (p. ej., por reintentos o un eje con noticias largas), **nunca** congelar el texto en `0 s` ni retroceder el porcentaje; recalcular la nueva banda y explicar brevemente: *"Tardando más de lo previsto por volumen de noticias — nuevo estimado: ~3 min"*.

---

## 4. Arquitectura por capas y flujo de datos

La solución respeta estrictamente los 6 contratos de arquitectura validados por `lint-imports`:

```mermaid
flowchart LR
    DB["adaptadores/base<br/>(telemetria_ia_repo + cache Observatorio)"] --> APP["aplicacion/estimacion_ia.py<br/>(arma PlanEjecucionIA + perfil HW)"]
    HW["adaptadores/ia/local_gestor.py<br/>(gpu_alta / gpu_media / cpu_16gb)"] --> APP
    APP --> DOM["dominio/ia/estimador.py<br/>(PURO: priors, EWMA, P50/P85, ETA)"]
    DOM --> APP
    APP --> API["api/rutas/ia.py<br/>GET /api/v1/ia/estimacion"]
    APP --> SSE["aplicacion/analisis_ia.py + trabajos.py<br/>emite ia_avance + plan_progreso"]
    API --> UI1["interfaz: PanelGenerarInforme.tsx<br/>(banda antes de lanzar)"]
    SSE --> UI2["interfaz: TarjetaProgreso.tsx<br/>(barra ponderada + ETA + latido vivo)"]
```

### Responsabilidades por módulo (propuesto)

| Capa | Archivo | Responsabilidad | Restricción verificada |
|---|---|---|---|
| **Dominio** | `codigo/inversor/dominio/ia/estimador.py` *(nuevo)* | Funciones puras: `PlanEjecucionIA`, `MuestraVelocidadIA`, `EstimacionTiempoIA`, `estimar_duracion_plan()`, `recalcular_eta_vivo()` | Cero E/S, cero `sqlite3`, cero `os/sys`, cero imports de `adaptadores` o `aplicacion` |
| **Adaptadores (Base)** | `codigo/inversor/adaptadores/base/migraciones/` + `ia_telemetria_repo.py` *(nuevo)* | Nueva tabla `telemetria_ia` en SQLite con `(id, creado_en, proveedor, modelo, perfil_hw, tarea, tokens_in, tokens_out, duracion_ms, fue_cold_start, exito)` e índice por `(proveedor, modelo, perfil_hw, tarea, creado_en)` | Todo SQL encerrado en `adaptadores/base/` |
| **Aplicación** | `codigo/inversor/aplicacion/estimacion_ia.py` *(nuevo)* | Arma el `PlanEjecucionIA` leyendo dossier/caché del Observatorio, hardware detectado y últimas N métricas de `telemetria_ia_repo`; delega la matemática al dominio | No importa SDKs de IA ni SQL directo |
| **Aplicación (Ejecución)** | `codigo/inversor/aplicacion/analisis_ia.py`, `observatorio_ia.py` y `trabajos.py` | 1) Emite evento SSE de avance al terminar **cada** lector (`observatorio_ia.py`) y al cambiar de sub-etapa; 2) Persiste telemetría por llamada; 3) Adjunta el ETA recalculado en el payload de progreso | Mantener estado SSE compatible con `DatosEvento` |
| **API** | `codigo/inversor/api/rutas/ia.py` y `esquemas/ia.py` | Nuevo endpoint `GET /api/v1/ia/estimacion?corrida_id=...&proveedor=...&forzar=...` y nuevos campos tipados en OpenAPI | Regenerar `codigo/openapi.json` y `interfaz/src/api/esquema.d.ts` |
| **Interfaz** | `PanelGenerarInforme.tsx`, `trabajos.tsx`, `TarjetaProgreso.tsx` | Mostrar tarjeta compacta con banda `P50–P85`, desglose de pasos y fuente en el modal; mostrar ETA humano y barra ponderada en la tarjeta flotante | Textos escapados, accesibilidad WCAG 2.2 AA (`aria-live="polite"`) |

---

## 5. Contratos propuestos de API y SSE

### 5.1. Endpoint pre-corrida: `GET /api/v1/ia/estimacion`

**Parámetros de consulta:**
- `proveedor`: `"local" | "gemini" | "claude" | "openai" | "openrouter"` (opcional; toma el activo)
- `modelo`: `str | None` (opcional; toma el seleccionado para ese proveedor)
- `corrida_id`: `int | None` (opcional; toma la última corrida o estima sobre el dossier vigente)
- `forzar`: `bool = False` (si `True`, no descuenta caché)

**Respuesta JSON (`200 OK`, propuesta):**

```json
{
  "proveedor": "local",
  "modelo": "qwen3:14b",
  "perfil_hardware": "gpu_alta",
  "paralelismo": 1,
  "p50_segundos": 495,
  "p85_segundos": 670,
  "etiqueta_rango": "8 a 11 minutos",
  "origen": "calibrado",
  "muestras_equipo": 23,
  "tok_s_salida_estimado": 54.8,
  "desglose": {
    "llamadas_totales": 22,
    "llamadas_cacheadas": 0,
    "lectores_observatorio": 17,
    "analistas_y_secciones": 5,
    "incluye_carga_modelo": true
  },
  "nota_transparencia": "Calibrado con 23 ejecuciones previas de qwen3:14b en este equipo (~55 tok/s, ejecución secuencial local)."
}
```

### 5.2. Extensión de eventos SSE (`trabajos.py`)

Agregar campos opcionales retrocompatibles a `DatosIAAvance` (o un nuevo subtipo dentro de `EventoAPI`) y emitirlos al completar cada lector del Observatorio y cada sección:

```json
{
  "tarea": "lector_noticias",
  "seccion": null,
  "proveedor": "local",
  "modelo": "qwen3:14b",
  "tokens_salida": 1548,
  "palabras": 910,
  "transcurrido_ms": 28134,
  "paso_indice": 9,
  "pasos_totales_estimados": 22,
  "progreso_ponderado": 0.41,
  "eta_p50_segundos": 310,
  "eta_p85_segundos": 415,
  "etiqueta_eta": "~5–7 min restantes",
  "detalle_subpaso": "Observatorio: eje 7/17 completado (AR-FIS)"
}
```

Además, mientras Ollama está generando tokens dentro de una llamada larga (que puede durar 25–75 s), el hilo de trabajo ya emite latidos cada ~15 s: si `observatorio_ia.py` actualiza el texto activo del contexto (`detalle("observatorio", "Leyendo eje 7/17 (AR-FIS) con qwen3:14b...")`), `ultimoLatidoMs` y `ultimaLinea` en `TarjetaProgreso` se mantienen frescos y desaparece el contador congelado de `hace 224 s`.

---

## 6. Mejora complementaria recomendada: Timeout adaptativo para modelos locales

En el log de la corrida `#8` se registró **1 timeout evitable** (`AR-ACT` cortó justo a los `90.020 ms`):

- Hoy `PLAZOS_TAREA_S["lector_noticias"]` es **90 s** fijos para todos los proveedores.
- En un modelo nube (Gemini/Claude) 90 s sobra, pero en **local con un modelo razonador (`14B` + `<think>`)**, un eje cargado de noticias argentinas (`AR-ACT`) con 3.500 tokens de entrada y 2.500 tokens de pensamiento+respuesta a 45 tok/s puede requerir `65–110 s`.

**Propuesta concreta para incluir junto con el RFC:**
- Mantener `PLAZOS_TAREA_S` intactos como contrato base para nube y pruebas unitarias.
- Aplicar un multiplicador de plazo en `PasarelaIA` **solo cuando el proveedor es `local`**, parametrizado por perfil de hardware:
  - `gpu_alta`: `× 1.6` (p. ej. `lector_noticias` sube de `90 s` a `145 s`, acotado a un máximo de `240 s`)
  - `gpu_media`: `× 2.0` (`180 s`)
  - `cpu_16gb`: `× 3.0` (`270 s`)
- Registrar en la telemetría el tiempo real antes de cortar y explicar ese límite en la estimación pre-corrida.

---

## 7. Observabilidad, métricas de éxito y plan de pruebas

### 7.1. Métricas objetivo (KPIs de ingeniería)

| Métrica | Definición | Meta |
|---|---|---|
| **Error relativo mediano (MAPE) calibrado** | $\|T_{\text{real}} - \text{P50}\| / T_{\text{real}}$ con $N \ge 10$ muestras | $\le 25\%$ |
| **Cobertura de banda P85** | % de corridas donde $T_{\text{real}} \le \text{P85}$ | $\ge 80\%$ |
| **Cobertura de banda inicial (sin historial)** | % de primeras corridas dentro de $[0{,}65 \cdot \text{P50},\; 1{,}25 \cdot \text{P85}]$ | $\ge 75\%$ |
| **Frescura visual en `TarjetaProgreso`** | Tiempo máximo entre eventos `ultimaLinea` / latidos SSE durante análisis IA | $\le 15\text{ s}$ |

### 7.2. Estrategia de verificación (sin red ni llamadas reales a IA)

1. **Pruebas unitarias y basadas en propiedades (`codigo/tests/propiedades/` y `unidad/`):**
   - Determinismo puro de `estimar_duracion_plan()` y `recalcular_eta_vivo()` (mismas entradas $\Rightarrow$ mismo resultado).
   - Monotonía (con Hypothesis): agregar pasos pendientes o reducir `tok/s` nunca disminuye `P50`/`P85`; aumentar pasos cacheados nunca aumenta la estimación.
   - Tolerancia a anomalías: muestras corruptas (`duracion_ms <= 0`, `tokens == 0`, outliers `> 10x`) no producen divisiones por cero, `NaN` ni ETAs negativos.
2. **Pruebas de persistencia e integración (`codigo/tests/integracion/`):**
   - Migración limpia de SQLite agregando `telemetria_ia` en bases nuevas y existentes sin perder datos previos.
   - `GET /api/v1/ia/estimacion` validado contra `openapi.json` y contrato TypeScript (`esquema.d.ts`).
   - Flujo SSE de `analisis_ia` con cliente simulado emitiendo avances incrementales por cada lector del Observatorio y recalculando ETA sin violar `DatosIAAvance`.
3. **Pruebas de interfaz (`interfaz/`, Vitest + Playwright):**
   - Renderizado de la banda en `PanelGenerarInforme` en modo *estimación inicial* y *calibrado* (y actualización reactiva al cambiar proveedor de `local` a `gemini` o tildar caché/forzar).
   - Actualización de `TarjetaProgreso` con `progreso_ponderado` y `etiqueta_eta` sin desmontar la tarjeta ni provocar saltos de accesibilidad (`axe-core`).

---

## 8. Plan de implementación incremental y riesgos

### 8.1. Entregables por fase

| Fase | Alcance | Valor entregado |
|---|---|---|
| **Fase 1 — Visibilidad inmediata y timeout local** | Emitir avance SSE por cada eje en `observatorio_ia.py` + `TarjetaProgreso` muestra sub-paso vivo + timeout adaptativo para `local` | Elimina de inmediato el `"hace 224 s"` congelado y el timeout de `AR-ACT` |
| **Fase 2 — Telemetría SQLite + Motor puro de estimación** | Tabla `telemetria_ia` + `dominio/ia/estimador.py` + endpoint `GET /api/v1/ia/estimacion` + banner previo en `PanelGenerarInforme` | El usuario sabe cuántos minutos va a demorar *antes* de lanzar el análisis |
| **Fase 3 — ETA en vivo recalibrado** | Recalibración intra-corrida en `ia_avance` + rango humano suavizado en `TarjetaProgreso` | La tarjeta flotante va ajustando los minutos restantes en tiempo real |

### 8.2. Matriz de riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Primer paso incluye carga de modelo en RAM/VRAM (~5–10 s) e infla el `tok/s` medido para todo el resto | ETA inicial pesimista | Marcar `fue_cold_start = True` en la primera llamada tras >4 min inactivo y excluirla del cálculo de `v_out_hist` |
| Usuario cambia de GPU/notebook o actualiza Ollama y la velocidad histórica queda vieja | Estimación descalibrada | Indexar siempre por `perfil_hw` y usar EWMA ($\alpha = 0{,}30$) que converge en ~5–8 llamadas al ritmo nuevo |
| Descarga de modelo local en curso compite con CPU/disco | Desvío fuerte de la banda | Detectar descargas activas o superación de `P85` y mostrar aviso claro sin congelar en `0 s` |
| Regresión de arquitectura (`lint-imports`) al consultar estado del hardware/caché desde estimador | Falla CI (`verificar.ps1`) | Mantener `dominio/ia/estimador.py` 100% puro recibiendo dataclasses ya construidos por `aplicacion/estimacion_ia.py` |

---

## 9. Decisiones abiertas para cerrar antes de implementar

1. **Bloqueo preventivo cuando no hay GPU (`cpu_16gb`):** si la estimación pre-corrida en CPU puro da **25–40 minutos** para los 17 ejes completos, ¿mostramos solo una advertencia informativa o agregamos un check opcional *"Modo rápido en CPU: solo analistas + resumen (sin leer los 17 ejes del Observatorio)"*?
2. **Factor `<think>` oculto:** Ollama reporta los tokens totales de salida (`eval_count`) sin separar pensamiento de JSON; usar el promedio observado por familia (`qwen3`, `deepseek-r1`, `gemma3`) ya captura ambos en la práctica. ¿Querés mostrar en el modal una nota corta explicando que `qwen3` / `deepseek-r1` demoran más por su razonamiento interno frente a `gemma3`?
3. **Orden de ejecución sugerido:** ¿Avanzamos primero con las **Fases 1, 2 y 3 juntas** una vez que termine tu corrida `#8` actual, o preferís priorizar otra cosa antes?
