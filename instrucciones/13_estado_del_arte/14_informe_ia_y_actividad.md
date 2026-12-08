# 14 · Informe del mes, IA rápida y Actividad

Pedido de la persona (08/12/2026), con una captura del aviso "Generando el informe… IA: explicando los planes a
3 y 6 meses…":

1. No hay un lugar claro en el menú para leer el informe completo con el análisis de IA, ni se entiende cómo se
   recalcula después.
2. Con IA, la corrida tarda mucho y no se sabe si está trabajando o colgada.
3. Quiere una "consola" dentro de Inversor para ver qué está haciendo la parte determinista.
4. Más rapidez **sin bajar la calidad**.

Lo construyen E6 (trabajos, eventos, vigilancia y una vista mínima en la interfaz actual), E8b (análisis por
secciones, en paralelo) y E10 (pantallas Informe y Actividad). La pasarela de modelos (límites, reintentos y
respaldo) está en `15_pasarela_ia.md`.

## 1. Principios

1. **Lo determinista primero.** El informe por reglas está completo y a la vista apenas termina el cálculo. La
   IA llega después, sección por sección, y nunca lo frena.
2. **Siempre se sabe qué pasa.** Mientras algo corre, nunca pasan más de 5 s sin una señal. Si algo tarda más de
   lo normal, se dice qué se está esperando y cuánto suele tardar. "Colgado" solo se dice cuando el vigilante lo
   comprueba, y en ese caso esa tarea se corta y el resto sigue.
3. **Más rápido sin perder calidad.** Las mejoras que no cambian lo que se le pide a la IA (paralelismo, caché,
   contexto más chico, reutilización) se aplican siempre. Las que podrían cambiar la calidad (otro modelo, menos
   razonamiento) solo si pasan la evaluación del §5.4.

## 2. La corrida en dos trabajos

| Trabajo | Carril | Pasos | Termina con |
|---|---|---|---|
| `informe_mensual` (determinista) | `calculo` | respaldo, descarga, calidad, métricas, reglas, cartera, proyección, planes, guardado (el paso `ia` sale de acá) | Corrida guardada y visible: "Informe listo" |
| `analisis_ia` (si se pidió) | `ia` | Las tareas de IA del §3, cada una con su estado | Una **versión** de análisis de esa corrida, con sus secciones |

- **Dos carriles** (amplía ADR-013): uno de cálculo y uno de IA, cada uno con un trabajo a la vez. Mientras la
  IA escribe, la persona puede recalcular un plan o generar otro informe sin descarga.
- El análisis lee una corrida ya guardada: nunca la modifica.
- **Los ajustes que propone la IA son una propuesta.** Hoy se aplican solos a la cartera. En la versión 3, el
  código los acota igual que hoy y arma una **variante "con ajustes de la IA"** con sus compras. "Este mes"
  muestra la cartera por reglas y un aviso: "La IA propone 2 ajustes dentro de los límites. [Ver y usar]".
  "Aprobar" registra cuál variante eligió la persona (nunca se pisa nada). Esto evita que la lista de compras
  cambie sola dos minutos después de mostrarse. El golden master sin IA no cambia; el que usa la IA simulada
  cambia solo en eso, y E6 lo autoriza.
- **Análisis por versiones:** "Regenerar análisis" crea la versión siguiente. Las anteriores quedan y se pueden
  ver.

## 3. El análisis con IA más rápido

### 3.1 Qué hace hoy y dónde se pierde tiempo

`06` §2: cuatro analistas con búsqueda → estratega → revisor (hasta una corrección) → redactor → verificador →
explicación de planes. La explicación de los planes **va al final**, aunque solo usa los planes deterministas:
es justo el paso de la captura.

### 3.2 Nuevo orden (grafo de dependencias)

```text
t=0 ─┬─ Analista Argentina ─┐
     ├─ Analista Mundo ─────┤
     ├─ Analista Acciones ──┼─→ Estratega → [código: acota y arma la variante] → Revisor ─┬─ Redactor: resumen ──────┬─→ Verificador (por sección, en paralelo)
     ├─ Analista Renta fija ┘                                                           ├─ Redactor: Argentina ────┤
     │                                                                                  ├─ Redactor: Mundo ────────┤
     │                                                                                  └─ Redactor: qué vigilar ──┘
     └─ Explicar planes (solo depende de los planes deterministas) → Verificador
```

- **Explicar planes arranca en el segundo cero**, en paralelo con los analistas.
- **El redactor se parte en secciones** que se escriben en paralelo con el mismo contexto. Cada sección se
  verifica apenas termina.
- **La costura de dependencias es código** (`aplicacion/ia.py`): un grafo explícito, probado, con un
  `ThreadPoolExecutor` del carril `ia`. La concurrencia real la pone el limitador de la pasarela (`15` §6): en
  nivel gratuito, las tareas salen de a una, y la interfaz lo dice ("Nivel gratuito: las consultas van de a una
  para no pasar el límite").
- Mismo contenido, mismas instrucciones y mismos modelos: no cambia la calidad.

### 3.3 Plazos por tarea

| Tarea | Plazo total (reintentos incluidos) | Esperado (para avisar "tarda más de lo normal") |
|---|---|---|
| Analista con búsqueda | 180 s | p90 de las últimas 10 corridas con ese proveedor (por defecto 60 s) |
| Estratega, revisor | 120 s | ídem (por defecto 40 s) |
| Cada sección del redactor, explicar planes | 90 s | ídem (por defecto 30 s) |
| Verificador por sección | 60 s | ídem (por defecto 15 s) |

Reemplazan los 300 s por llamada de `06` §7. Al vencer, la tarea falla con su motivo, la sección queda "No se
pudo generar" con "Reintentar sección", y el resto sigue.

## 4. Señales de vida y vigilancia

### 4.1 Eventos

Los trabajos emiten eventos (tabla `eventos_trabajo`, flujo SSE de `03` §9.3):

| Tipo | Cuándo | Datos |
|---|---|---|
| `paso` | Empieza o termina un paso | paso, estado, duración |
| `detalle` | Cada subtarea: cada serie descargada, cada regla probada, cada plan, cada tarea de IA | texto, avance 0–1, métricas (filas, ventanas, caminos, desde copia) |
| `latido` | Cada 2 s mientras un paso corre sin emitir otra cosa | paso, qué espera ("respuesta de Gemini", "BCRA"), transcurrido, esperado |
| `aviso` | Tarda más de lo esperado, una fuente falló, se usó copia, respaldo de IA, límite de cuota | texto, nivel |
| `ia_avance` | Al menos cada 1 s durante la transmisión de una tarea de IA | tarea, proveedor, modelo, tokens de salida, palabras, transcurrido |
| `seccion_lista` | Una sección de IA quedó validada | sección, versión |
| `fin` | Termina el trabajo | estado, corrida o análisis |

Reglas: los eventos **nunca** llevan secretos ni montos de la persona (solo cantidades, porcentajes, nombres de
pasos y fuentes); pasan por el filtro de redacción (`09` §9). `latido` e `ia_avance` son **transitorios**: solo
viajan por SSE y no se guardan. Los demás se guardan para los últimos 50 trabajos de cada tipo; `eventos_trabajo`
es un registro operativo y lo más viejo se borra al arrancar (la fila del trabajo nunca). Modelos de cada tipo:
`16` §2.3.

### 4.2 Vigilante

- Cada paso y subtarea declara su tiempo **esperado** y su **máximo**.
- Pasado el esperado: evento `aviso` "Tarda más de lo normal: esperando la respuesta de Gemini (suele tardar
  40 s, va 75 s)". No es un error.
- Pasado el máximo: la subtarea se cancela (las llamadas de red tienen límite de tiempo; la pasarela corta la
  espera) y se marca fallida con el motivo; el trabajo sigue con lo demás.
- Un hilo supervisor revisa cada 5 s que el trabajador haya mostrado progreso o esté esperando una operación con
  límite de tiempo. Si no, marca el trabajo `colgado`, lo cancela, guarda la pila de los hilos en el registro y
  lo informa. Así un cuelgue nunca dura en silencio.

### 4.3 Progreso medible

Donde se puede medir, el paso informa avance: series descargadas de N, ventanas de prueba histórica de N,
combinaciones del planificador de N, caminos de simulación, secciones de IA de N. La cabecera dice "Generando…
6 de 9" y la tarjeta de progreso muestra la última línea del registro.

## 5. Rapidez sin perder calidad

### 5.1 Siempre (no cambian lo que se le pide a la IA)

1. Determinista primero y análisis aparte (§2).
2. Grafo en paralelo (§3.2), respetando los límites del nivel (`15` §6).
3. **Caché de prompt del proveedor**: el contexto se ordena como [instrucciones comunes fijas] + [foto del mes,
   igual para todas las tareas] + [instrucciones del rol y pedido]. Así el prefijo común se reutiliza entre
   tareas (`PedidoLLM.prefijo_comun`). Cómo se activa en cada proveedor (explícito o automático) se verifica en
   su documentación al implementar.
4. **Foto compacta**: solo métricas ya calculadas, nunca series crudas. Presupuesto por rol (8.000 tokens de
   entrada por defecto, configurable) con una prueba que mide la foto.
5. **Búsquedas una vez por corrida**: cada analista busca lo suyo una vez; si se regenera el análisis el mismo
   día con los mismos datos, se reutilizan los resultados de los analistas (opción "Regenerar solo la
   redacción").
6. **Reutilización por huella**: si los datos, la configuración de IA y la versión de los textos no cambiaron,
   un análisis anterior se reutiliza al instante ("Análisis reutilizado del 08/12 14:10: los datos no cambiaron.
   [Regenerar igual]").
7. **Salidas acotadas**: esquema estricto y largo máximo por campo (`06` §3) y `max_tokens_salida` por tarea.
8. Deduplicación y caché de la pasarela (`15` §8).

### 5.2 Determinista

Ya cubierto en E4 (descarga en paralelo e incremental, `04` §4 y §6) y E5 (simulación vectorizada). E6 suma la
medición de cada paso para que los presupuestos de `01` §7 se vean en Actividad.

### 5.3 Solo si pasan la evaluación

- Modelo económico para alguna tarea de análisis (por ejemplo, explicar planes o una sección del redactor).
- Menos esfuerzo de razonamiento en tareas simples.

### 5.4 Evaluación de calidad (`inversor evaluar-ia`)

- **Casos**: 10 fotos fijas (sintéticas o de corridas viejas, que solo tienen datos de mercado y porcentajes),
  guardadas en `codigo/tests/evaluacion_ia/`.
- **Comparación**: configuración actual contra la candidata, en las mismas fotos.
- **Controles automáticos** (sin IA): esquema válido, cero cifras sueltas, cero marcas inexistentes, bandas
  respetadas, secciones completas, largo dentro de límites.
- **Juez**: el modelo principal compara de a pares, sin saber cuál es cuál y en los dos órdenes, con una
  rúbrica fija (fidelidad a los datos, claridad, utilidad, tono).
- **Se adopta** solo si los controles automáticos no empeoran y la candidata gana o empata en al menos el 45%
  de las comparaciones.
- Cuesta dinero: **solo la corre la persona o el agente con su permiso escrito**, con el costo estimado a la
  vista. El resultado queda en `instrucciones/evaluaciones/AAAA-MM-DD-ia.md`.
- `inversor evaluar-ia --simulada` corre lo mismo con el cliente simulado y sin juez (solo los controles
  automáticos): es gratis, no sale a internet y es el comando de verificación de E8b (`16` §5). Sin
  `--simulada`, el comando muestra el costo estimado y pide escribir `SI` antes de llamar.

### 5.5 Presupuestos (se miden con llamadas reales de la persona)

| Medida | Objetivo |
|---|---|
| Informe determinista visible | ≤ 30 s sin descarga · ≤ 3 min con descarga (`01` §7) |
| Primera señal del análisis con IA | ≤ 2 s |
| Primera sección de IA lista | ≤ 45 s (mediana, nivel pago) |
| Análisis completo | ≤ 2,5 min mediana · ≤ 4 min p95 (nivel pago); en gratuito se informa la estimación antes de empezar |
| Tiempo máximo sin señal mientras algo corre | 5 s |

## 6. Pantalla "Informe del mes"

Ruta `/informe` (el último) y `/informe/$corrida`. En la barra lateral, grupo **Resumen**: "Este mes" (qué
hacer) e "Informe del mes" (leer todo).

```text
┌ Informe de diciembre 2026 ────────────────────────────────────────────────────────────────────────┐
│ ● Completo · Datos del 08/12 14:02 · Análisis con IA: 4 de 6 secciones · Gemini (v2 de 2 ▾)          │
│                         [Regenerar análisis ▾]  [Exportar HTML]  [Imprimir]  [Ver actividad]          │
├───────────────────┬──────────────────────────────────────────────────────────────────────────────────┤
│ En este informe   │  1. Resumen                                                                     │
│ ● Resumen         │  Texto determinista + 4 cifras clave                                            │
│ ● Recomendación   │                                                                                  │
│ ● Planes 3 y 6 m  │  3. Planes a 3 y 6 meses                                                        │
│ ◐ Contexto        │  [tabla determinista]                                                           │
│ ○ Propuesta IA    │  ┌ ✦ Análisis con IA ──────────────────────────────────────────────────────┐    │
│ ● Costos          │  │ Escribiendo… 320 palabras · 18 s   ▒▒▒▒▒▒▒▒▒▒▒▒▒ (esqueleto)            │    │
│ ● Riesgos         │  └──────────────────────────────────────────────────────────────────────────┘    │
│ ● Qué cambió      │                                                                                  │
│ ● Datos y fuentes │                                                                                  │
│ ● Ficha técnica   │                                                                                  │
└───────────────────┴──────────────────────────────────────────────────────────────────────────────────┘
```

- **Diseño de lectura**: columna de texto de 720 px como máximo, índice fijo a la izquierda con el estado de cada
  sección (punto lleno: lista; medio: generándose; vacío: pendiente; ícono de alerta: falló), cifras con
  procedencia (`08` §6.3).
- **Secciones**: 1) Resumen; 2) Recomendación por reglas (cartera, compras, límites que actuaron; enlace a Este
  mes); 3) Planes a 3 y 6 meses (+ explicación de la IA); 4) Contexto: Argentina, Mundo, Acciones, Renta fija
  (analistas, con fuentes); 5) Propuesta de la IA (ajustes contra la cartera por reglas, en pp, con lo que el
  código acotó; objeciones del revisor; "Usar la variante con ajustes"); 6) Costos y rentabilidad neta
  (`13` §5); 7) Riesgos y qué vigilar; 8) Qué cambió desde el mes pasado; 9) Datos y fuentes (fechas, avisos de
  calidad, copias usadas); 10) Ficha técnica (tiempos por paso, proveedor y modelo por sección, respaldos,
  tokens, costo, versión del programa).
- **Estados de una sección de IA**: pendiente ("En cola"); generándose (esqueleto + "Escribiendo… 320 palabras ·
  18 s", que se actualiza con `ia_avance`); lista (texto, con el pie "Gemini · 21 s"); falló (motivo en
  lenguaje común + "Reintentar sección"); sin IA ("Este informe no tiene análisis con IA. [Sumar análisis con
  IA]").
- El texto de una sección aparece **completo y ya verificado** (regla de cifras de `06` §4): no se muestra texto a
  medio escribir.
- **Versión del análisis**: selector "v2 de 2 · 08/12 14:32 · Gemini"; las versiones anteriores se ven en solo
  lectura.
- **Regenerar análisis ▾**: "Todo el análisis", "Solo la redacción (reutiliza lo que encontraron los
  analistas)", "Con otro proveedor…".
- **Imprimir**: hoja de estilo de impresión (`08` §11), sin barra lateral, con el índice al principio.

### 6.1 Cómo se recalcula (queda explícito en el panel Generar informe)

| Opción | Qué hace | Tarda |
|---|---|---|
| Todo | Descarga datos, recalcula y, si está activada, analiza con IA | 1 a 3 min + IA |
| Recalcular sin descargar | Usa los datos guardados | ≤ 30 s |
| Solo el análisis con IA | Nueva versión del análisis sobre el informe actual | Lo que tarde la IA |
| Una sección | Desde el informe, "Reintentar sección" o "Regenerar sección" | Segundos |

Recalcular un plan con otro monto, plazo o riesgo sigue siendo instantáneo en Este mes (`05` §8) y no genera un
informe nuevo.

## 7. Pantalla "Actividad" (la consola de Inversor)

Ruta `/actividad` y `/actividad/$trabajo`. Se abre desde la barra lateral (Sistema → Actividad), desde
"Ver actividad" en la tarjeta de progreso y en el informe, con `Ctrl+Shift+A` y desde la paleta de comandos.

```text
┌ Actividad ────────────────────────────────────────────── [Simple | Técnica]  [⏸ Seguir abajo]  [Exportar] ┐
│ ● Trabajando · Informe de diciembre · 1 min 12 s            Último movimiento: hace 1 s        [Cancelar] │
├───────────────────────────────┬──────────────────────────────────────────────────────────────────────────┤
│ Cálculo                       │ Todo · Avisos y errores · Datos · Cálculo · IA        [Buscar…]           │
│ ✓ Respaldo            0,3 s   │ 14:02:01  Datos     BCRA · reservas: 3 datos nuevos (0,4 s)                │
│ ✓ Descarga           18,2 s   │ 14:02:01  Datos     data912 · AL30: sin cambios, se usa la copia de hoy    │
│ ✓ Calidad             0,8 s   │ 14:02:03  ⚠ Aviso   Yahoo · SPY tardó 6 s (suele tardar 1 s)               │
│ ✓ Métricas            1,1 s   │ 14:02:20  Cálculo   Tendencia 10 meses: 312 ventanas · aprueba             │
│ ◐ Planes        4,1 s ▓▓▓░░   │ 14:02:24  Cálculo   Plan moderado 3 meses: 62% de las combinaciones        │
│ ○ Guardado                    │ 14:02:25  Cálculo   Simulación: 3.000 caminos en 0,21 s                    │
│                               │ 14:02:31  IA        Explicar planes (Gemini): escribiendo… 410 palabras    │
│ Análisis con IA               │ 14:02:40  ⚠ IA      Gemini (gratuito): límite por minuto, sigue en 20 s    │
│ ◐ Analistas      3 de 4  38 s │ 14:02:41  IA        Mundo: respaldo con Claude                             │
│ ✓ Explicar planes        21 s │                                                                            │
│ ○ Estratega                   │                                                                            │
└───────────────────────────────┴──────────────────────────────────────────────────────────────────────────┘
│ Anteriores: 08/12 14:02 · 2 min 40 s · ✓   07/12 09:15 · 1 min 58 s · ⚠ parcial   …                    │
```

- **Cabecera de vida** (componente `IndicadorVida`): estado con ícono y texto — "Trabajando", "Esperando una
  respuesta externa", "Tarda más de lo normal", "Detenido por un error", "Terminado" — y "Último movimiento: hace
  N s", que se actualiza cada segundo. Pasado el tiempo esperado se pone en tono de aviso y dice qué espera.
- **Columna de pasos**: los del carril de cálculo y, aparte, las tareas del análisis con IA, con duración,
  barra de avance si se puede medir, y proveedor de cada tarea de IA.
- **Registro en vivo**: lista virtualizada, desplazamiento automático que se pausa al subir o con "Seguir
  abajo"; filtros (Todo, Avisos y errores, Datos, Cálculo, IA), búsqueda.
- **Vista técnica**: tipografía monoespaciada, con nivel, módulo, duración en ms e identificadores: la "consola".
  La vista simple usa frases.
- **Anteriores**: las últimas 50 corridas con duración y resultado; abrir una muestra su registro (solo lectura).
- **Exportar**: `.txt` con la actividad de un trabajo, ya sin secretos ni montos (`09` §9).
- **Accesibilidad**: el registro es `role="log"`; solo se anuncian cambios de paso, avisos y el final (no cada
  línea).

### 7.1 Tarjeta de progreso (reemplaza al aviso de la captura)

```text
┌──────────────────────────────────────────────────┐
│ ◐ Generando el informe de diciembre     1:12     │
│ Planes · 62% de las combinaciones                │
│ ─────────────────────────────▓▓▓▓▓▓░░░░ 6 de 9   │
│ ✦ IA: 2 de 6 secciones · Mundo escribiendo…      │
│ ● Último movimiento: hace 1 s                    │
│ [Ver actividad]                       [Cancelar] │
└──────────────────────────────────────────────────┘
```

- Abajo a la derecha, no bloquea; se pliega a una píldora "◐ Generando… 6 de 9".
- Al terminar lo determinista: "Informe listo. El análisis con IA sigue en segundo plano. [Ver informe]".
- Si algo tarda más de lo normal, la línea "Último movimiento" pasa a tono de aviso y dice qué espera.
- Hasta E10 (interfaz vieja), E6 agrega a la tarjeta actual el paso, la última línea del registro, el
  "Último movimiento: hace N s" y "Ver actividad", que abre una lista simple en vivo (todo con `esc`).

## 8. API

| Método y ruta | Qué hace |
|---|---|
| `POST /api/v1/trabajos` | `{tipo: "informe_mensual", opciones: {descargar, ia: proveedor \| null}}` crea el trabajo de cálculo y, si hay IA, el de análisis encadenado |
| `GET /api/v1/actividad` | Trabajos recientes (los dos carriles) con estado, duración y resultado |
| `GET /api/v1/trabajos/{id}/eventos` | SSE (ya existe); acepta `?tipos=` para filtrar |
| `GET /api/v1/trabajos/{id}/exportacion` | Registro del trabajo en texto, sin secretos ni montos |
| `GET /api/v1/informes/{id}/analisis` | Versiones del análisis de una corrida |
| `GET /api/v1/informes/{id}/analisis/{version}` | Secciones con estado, texto, proveedor, modelo, tiempos |
| `POST /api/v1/informes/{id}/analisis` | Nueva versión `{proveedor?, reutilizar_analistas: bool}` → 202 con el trabajo |
| `POST /api/v1/informes/{id}/analisis/{version}/secciones/{seccion}/reintento` | Reintenta una sección |
| `POST /api/v1/informes/{id}/variante` | `{variante: "reglas" \| "con_ajustes_ia", analisis_version?}`; agrega, nunca pisa |

Cuerpos y respuestas: `16` §2.3 a §2.5. Un pedido de informe con IA cuando el carril `ia` está ocupado responde
`409 carril_ocupado` y no crea nada; si el cálculo falla o se cancela, el análisis encadenado queda `cancelado`
(`16` D-17). La variante con ajustes no recalcula los planes a 3 y 6 meses (`16` D-20).

## 9. Datos

- **Migración 6 (E6)**: `trabajos` con `carril` y `padre_id`; `eventos_trabajo` con `tipo` y `datos_json`; y ya en
  E6 `analisis_ia` (corrida, versión, proveedor, modelo, estado, costo, `reutilizado_de`, variante),
  `secciones_ia` (una fila por intento de cada sección) y `elecciones_variante`, porque desde E6 el análisis se
  guarda fuera de la corrida, que no se puede modificar (`16` D-06).
- **Migración 9 (E8b)**: huellas de la foto, la configuración y los textos en `analisis_ia` (reutilización) y
  `resultados_analistas` ("Regenerar solo la redacción").
- DDL completo: `16` §2.11. Secciones, estados y contenido de cada una: `16` §2.5.

## 10. Pruebas

- **Orquestación** con el proveedor simulado y latencias programadas: el tiempo total se parece al camino crítico,
  no a la suma; explicar planes arranca en el segundo cero; una sección que falla no frena a las demás;
  reintentar una sección funciona; la reutilización por huella no llama a la IA.
- **Vigilante** con reloj falso: aviso al pasar el esperado, corte al pasar el máximo, `colgado` detectado; nunca
  más de 5 s sin evento.
- **Recorrido de punta a punta** (Playwright, IA simulada de 3 s por tarea): el informe determinista se ve antes de
  que termine la IA; las secciones aparecen de a una; Actividad muestra eventos en vivo; "Cancelar" funciona.
- **Eventos**: ninguno contiene secretos ni montos de la persona.
- **Evaluación**: el arnés de §5.4 se prueba con un juez simulado; la evaluación real solo con permiso.
