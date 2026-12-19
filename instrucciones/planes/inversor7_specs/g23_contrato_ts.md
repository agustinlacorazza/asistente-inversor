# G23 · Contrato para el motor TypeScript («Decidir hoy» por plazo)

Autor: Dev backend. Quién lo implementa: el agente TypeScript, sobre lo que ya está en Python (rama `v5/g23-decidir-por-plazo`).
Fuente de verdad del comportamiento: `codigo/inversor/dominio/planes/decision.py`, `codigo/inversor/dominio/cartera/decision_plazo.py`,
`codigo/inversor/aplicacion/contexto_decision.py` y `codigo/inversor/aplicacion/aprobacion_decision.py`. Casos con cifras:
`g23_casos_economista.md`. Ejemplo trabajado en JSON: `interfaz/src/motor/__vectores__/decision_plazo_caso1.json`.
Paridad: `interfaz/src/motor/__vectores__/decision_plazo.json` (500 vectores).

Todo en puntos porcentuales (0 a 100) salvo que diga otra cosa. Orden de clases (igual en Python `CLASES` y TS `CLASES_RIESGO`):
`[mercado_amplio, tecnologia_ia, energia, refugio, cripto, acciones_ar, bonos_usd, pesos, dolares, liquidez]`.

## 1. Claves

`HorizontePlan = "largo" | "moderado_3" | "moderado_6" | "alto_3" | "alto_6"`. Plazo en meses: 12, 3, 6, 3, 6. La matriz de
escenarios de cada clave es la de su plazo (`"3"`, `"6"` o `"12"` del paquete): ya viene dentro de `ctx.planes[clave].escenarios`.
`plazoMeses` sale de `ctx.planes[clave].meses`. Ya no existen `"moderado"` ni `"alto"` como clave del motor ni del servidor: la
aprobación con otra clave responde 422 (`validacion`, `campos.horizonte`).

`ctx.etiquetas_version` pasó de 1 a 2 (cambió la forma de `planes`).

## 2. `ctx.planes[clave]` (campos exactos)

`ctx.planes` es `Partial<Record<HorizontePlan, PlanContexto>>`. Tiene una entrada por cada clave que el paquete trae. Si el paquete no
está `ok`, `ctx.planes = {}`. Una clave de plazo ausente significa «no hay plan generado para ese plazo» (ver §4.3).

| Campo | Tipo | Notas |
|---|---|---|
| `clave` | `HorizontePlan` | igual a la llave |
| `plan` | `"largo" \| "moderado" \| "alto"` | |
| `meses` | `12 \| 3 \| 6` | |
| `horizonte` | `HorizontePlan` | igual a `clave` (se mantiene el campo viejo) |
| `mundo` | `"pesos_reales" \| "dolares"` | en `dolares` el esperado es una estimación (O7): el texto dice «estimado» |
| `pesos_clase` | `number[10] \| null` | el reparto objetivo de la clave. `null` solo si no hay caución o el paquete está incompleto |
| `dentro_de_clase` | `Record<clase, Record<ticker, q>>` | los instrumentos del **plazo** (O1) y la parte `q` de cada uno dentro de su clase. Incluye `liquidez: {LIQUIDEZ: 1}` y `dolares: {DOLARES: 1}` si existen |
| `justificado` | `boolean` | `true` si el reparto pasa el piso y el riesgo aceptado. `false`: refugio o sin datos (plazo) / asignación de largo plazo que espera menos que quedarse en liquidez (`largo`) |
| `motivo` | `string` | `""` si justificado; si no, el texto que se muestra tal cual |
| `origen` | `"plan" \| "refugio" \| "estrategia" \| "sin_datos"` | `plan`: el que elige «Planes». `refugio`: ninguno pasa el piso. `estrategia`: `largo`. `sin_datos`: sin caución o paquete incompleto |
| `piso` | `number \| null` | fracción real: `max(0, esperado real de la liquidez)` del plazo. También para `largo` (O3) |
| `tope` | `number \| null` | CVaR aceptado (fracción). `null` en `largo` |
| `prob_max` | `number \| null` | chance máxima de perderle a la inflación (fracción). `null` en `largo` |
| `robustez`, `curvas`, `limites`, `escenarios`, `real` | como antes | `escenarios` y `real` son los del plazo de la clave |
| `calendario` | `Record<ticker, {fecha, texto}[]>` | vencimientos de los instrumentos del plan (O8: «Vence LT03: pasarlo a caución»). Solo tickers con eventos |
| `procedencia` | `{fecha_paquete, huella_paquete, plazo_meses, fuente_inflacion, supuesto}` | I14. Cualquiera puede ser `null`: se muestra «s/d», nunca un valor inventado |
| `alineado_con_planes` | `boolean \| null` | **solo `largo`**: ¿`construir(perfil, bonos, letras, tendencias)` da lo mismo que `paquete.largo` (±0,01 pp en las 10 clases)? `null` si no se pudo calcular |
| `diferencia_pp` | `number \| null` | **solo `largo`**: mayor diferencia por clase, en pp |

`tope` y `limites` ya existían; `tope` pasa a poder ser `null` (en `largo` ya lo era en el paquete). `ctx.precios` ahora incluye los
precios de los instrumentos de los planes (IBIT, acciones argentinas, bonos y letras del plazo, DOLARES) que la corrida no traía
(`setdefault`: el precio de la corrida manda). `ctx.lotes` tiene 1 para cada uno. No hace falta tocar `precios` en el cliente.

`pesos_clase` es el que saca `calculo.elegir_reparto`, la misma función que usa `calcular` (Planes): mismo `p_max`, mismo piso,
mismo riesgo aceptado (`topes.defecto`). Por eso el reparto por clase de «Decidir hoy» es idéntico al de la tarjeta de «Planes»
para cada clave de plazo justificada (I8). «Planes» permite ajustar el tope a mano: «Decidir hoy» usa siempre el tope por defecto
(decirlo en pantalla: «reparto con el riesgo estándar del plan»).

### 2.1 Qué es `pesos_clase` cuando no está justificado (O2, caso 2)

- Plazo, ningún reparto cumple piso o riesgo: **reparto de refugio**, determinista. Entre `liquidez` y `pesos`, la de mayor
  `mu` real esperado del plazo (`ctx.planes[clave].real.por_clase`; empate gana liquidez). Si gana `pesos` (y hay letra en
  `dentro_de_clase.pesos`): `pesos = max(0, min(limites.max_clase.pesos, limites.tesoro, limites.argentina, 100 - limites.liquidez_minima))`
  y `liquidez = 100 - pesos`. Si no: 100 % liquidez. Cero renta variable, cero bonos en dólares, cero dólares. Planes, en ese caso, no
  compra nada (`sin_plan`); «Decidir hoy» muestra el refugio rotulado «lo menos malo», no «recomendado», con el esperado con signo
  aunque sea negativo.
- Plazo, sin caución (no hay `liquidez` en `dentro_de_clase`) o paquete incompleto: `pesos_clase = null`, `justificado = false`, motivo
  «Sin tasa de caución ni BADLAR: no hay con qué armar el plan.» o «El paquete de planes está incompleto…». No se propone ni se inventa
  nada: la compra es 100 % `LIQUIDEZ` (§4.3).
- `largo`: `pesos_clase = paquete.largo` siempre (es la política de la persona; no se reemplaza), con `justificado = false` y el motivo
  «Tu asignación de largo plazo espera ganarle menos a la inflación que quedarte en liquidez…» si `esperado(largo, escenarios 12m) < piso - 1e-9`.
  Se rotula «no justificado hoy» y se deja decidir (O3).

## 3. Qué hace `recalcular(ctx, entrada)`

1. `planCtx = ctx.planes[entrada.horizonte]`.
2. **`largo`**: igual que hoy: `construirDetallado(perfil, bonos_disponibles, letras_disponibles, {tendencias, ajustes})`.
   Nada más cambia (`alineado_con_planes` es solo informativo: si es `false`, mostrar la diferencia y que manda el paquete de Planes
   para el reparto por clase; no comprar «otra cosa» en silencio).
3. **Plazo** (`moderado_3`, `moderado_6`, `alto_3`, `alto_6`): `filasDesdePlan(planCtx ?? entradaSinPlan(clave), perfil, ajustes)` (§4).
   **No** se llama a `construirDetallado`: nada del filtro de tendencia (ya está dentro de `mu`; contarlo dos veces es la falla 6 del
   Economista), nada de `deseado = pesos - min_liquidez` (le sacaría 5 pp a la letra), y la liquidez es el residual explícito.
4. `pesosPorClase = agregarPesosPorClase(filas)` (igual que hoy: `LIQUIDEZ` va a `liquidez`; redondeo a 2 decimales).
5. `infracciones = cumple(pesosPorClase, planCtx.limites)` **más** `controlesDeRiesgo(planCtx, riesgo.esperado, riesgo.cvar)` (O6):
   solo si la clave no es `largo` y `planCtx.justificado`:
   - `esperado < piso - 1e-6` → `{clave: "piso", valor: esperado, limite: piso, texto: "Con estos ajustes el reparto espera menos que la inflación o que quedarte en liquidez."}`
   - `cvar > tope + 1e-9` → `{clave: "cvar", valor: cvar, limite: tope, texto: "Con estos ajustes la pérdida en el peor 5 % supera el riesgo aceptado del plan."}`
   La tolerancia del piso es 1e-6 porque los escenarios `R` van redondeados a 6 decimales. Un ajuste de IA que provoca alguno de los
   dos «contradice el piso» / «supera el riesgo aceptado» y no se aplica por defecto.
6. `riesgo`, `contraInflacion`, `compras`: sin cambios (con `planCtx.escenarios` y `planCtx.real` del plazo de la clave). `huellaEntrada`
   ya incluye `horizonte`: ahora es la clave de 5 valores.
7. `impactoPorPropuesta` usa el mismo camino (`filasDesdePlan` en plazo) para base y con propuesta.
8. Modo de compra por defecto para las claves de plazo: `aislado` (o `rebalanceo_compra`); `rebalanceo_compra_venta` exige una
   confirmación visible con el costo (O10: no ordenar vender por cambiar de plazo).

## 4. `filasDesdePlan(plan, perfil, ajustes)` paso a paso

Entrada: `plan = {clave, pesos_clase, dentro_de_clase, justificado}` (la entrada de `ctx.planes`), `perfil.limites` con
`max_por_instrumento`, `max_por_tema`, `max_deuda_tesoro_ar`, `min_liquidez`, `banda_clase_pp`, `banda_instrumento_pp`. Salida
`{filas, recortes, recortesDetalle}` con el mismo formato que `construirDetallado`. Tolerancia `TOL = 1e-9`. Todo en `number`
(doble IEEE): las mismas operaciones en el mismo orden dan el mismo resultado que Python.

**4.0 Orden.** Clases en el orden de `CLASES` sin `liquidez`; dentro de cada clase, tickers por orden alfabético de código
(`[...].sort()`; los tickers son ASCII). El orden fija las sumas y el desempate de `compras`.

**4.1 Reparto por instrumento.** `w = plan.pesos_clase`; si no es una lista de 10 números: `w = [0,0,0,0,0,0,0,0,0,100]`.
Para cada clase `c` (sin liquidez), con `partes = dentro_de_clase[c]`:
- Tomar solo los `q > 0`, ordenados por ticker. `total = Σ q` (en ese orden). Si no hay ninguno, `partes = {}`.
- Si `|total - 1| <= TOL` los `q` quedan; si no, `q = q / total` (se normaliza).
- Para cada ticker: `peso = w[c] > 0 ? w[c] * q : 0`; `base = peso` (se guarda para `estrategico`); motivo = `"Peso del plan " + clave`.
- Si `w[c] > 0` y no hay partes: la clase no tiene vehículo. No se pierde en silencio: `recortes.push("<Nombre> <w:.1f>% no tiene instrumento disponible: ese peso queda en liquidez.")`
  y `recortesDetalle.push({tipo: "sin_instrumento", objetivo: c, pedido_pp: w, aplicado_pp: 0, limite: null, grupo: ""})`.
  (El texto es informativo: la paridad se mide en los datos estructurados, no en los textos; `toFixed(1)` y `:.1f` difieren en los
  empates exactos.)
- Los tickers de una clase con `w[c] = 0` también entran con peso 0 (para que un ajuste de IA pueda subirlos).

**4.2 Ajustes de IA** (en el orden recibido; `cambiado[objetivo]` acumula lo aplicado):
- `esPesos = (objetivo es ticker de clase pesos) || objetivo == "pesos"`. Si `!plan.justificado && !esPesos`: no se aplica;
  `recortes.push("Se ignoró un ajuste sobre '<objetivo>': el plan no está justificado hoy.")`, detalle `{tipo: "plan_no_justificado", pedido_pp: delta, aplicado_pp: 0, limite: null}`. (I12: la IA no rescata renta variable en un refugio.)
- Si `objetivo` es un ticker del reparto: banda `banda_instrumento_pp`, tipo `banda_instrumento`.
  Si es una clase con al menos un instrumento (y no `liquidez`): banda `banda_clase_pp`, tipo `banda_clase`.
  Si no: `recortes.push("Se ignoró un ajuste sobre '<objetivo>': no está en la cartera.")`, detalle `{tipo: "fuera_de_cartera", ...}`, siguiente.
- `previo = cambiado[objetivo] ?? 0`; `aplicado = max(-banda, min(banda, previo + delta)) - previo`. Si `|aplicado - delta| > TOL`:
  texto `"Ajuste de <objetivo> recortado de <delta:+.1f> a <aplicado:+.1f> puntos (banda ±<banda>)."` y detalle `{tipo, objetivo, pedido_pp: delta, aplicado_pp: aplicado, limite: banda, grupo}`. `cambiado[objetivo] = previo + aplicado`.
- Ticker: `peso = max(0, peso + aplicado)`. Clase: para cada ticker de la clase `peso = max(0, peso + aplicado * q)` (se reparte **por `q`**, no en partes iguales, para conservar el reparto interno del plan). El motivo de la fila pasa a ser `motivo` del ajuste o `"Ajuste táctico"`.

**4.3 Límites del perfil (solo recortan).** En este orden:
1. Por instrumento: si `peso > max_por_instrumento + TOL` → `peso = max_por_instrumento`; texto `"<ticker> limitado al <max>% por instrumento."`, detalle `{tipo: "max_por_instrumento", objetivo: ticker, pedido_pp: antes, aplicado_pp: max, limite: max}`.
2. Por tema, para `tecnologia_ia` y `energia` **cada uno por separado** (como `construir_detallado`): `total = Σ pesos de la clase`; si `total > max_por_tema + TOL`: todos los de la clase `*= max_por_tema / total`; detalle `{tipo: "max_por_tema", objetivo: tema, pedido_pp: total, aplicado_pp: max_por_tema, limite: max_por_tema}`.
3. Deuda del Tesoro (`bonos_usd` + `pesos`): `tesoro = Σ`; si `tesoro > max_deuda_tesoro_ar + TOL`: `exceso = tesoro - max`; se recorta primero la clase `pesos` (`recorte = min(exceso, Σ pesos)`, todos `*= (Σ - recorte)/Σ`) y, si queda exceso `> TOL`, la clase `bonos_usd` (`*= (Σ - resto)/Σ`). Detalle `{tipo: "max_deuda_tesoro", objetivo: "bonos_usd+pesos", pedido_pp: tesoro, aplicado_pp: max, limite: max}`.

Los topes de renta variable total y de Argentina **no** se aplican acá: los marca `cumple` como infracción (igual que hoy).

**4.4 Liquidez, residual explícito.** `resto = 100 - Σ pesos (todas las clases menos liquidez, en orden)`. Si
`resto < min_liquidez - TOL`: todo `*= (100 - min_liquidez) / (100 - resto)`, `recortes.push("Se redujo todo proporcionalmente para dejar <min>% líquido.")`, `resto = min_liquidez`.

**4.5 Filas.** Una por ticker con `peso > 0`, en el orden de 4.0: `{ticker, clase, peso, estrategico: base, motivo}`. Al final
`{ticker: "LIQUIDEZ", clase: "pesos", peso: max(0, resto), estrategico: w[liquidez], motivo: "Caución o fondo money market: lo que el plan deja líquido"}`.
`clase: "pesos"` para `LIQUIDEZ` es la convención de siempre; `agregarPesosPorClase` la manda a `liquidez`. La suma de pesos es 100.

**4.6 `entradaSinPlan(clave)`** (clave de plazo ausente de `ctx.planes`, p. ej. paquete no `ok`): `{clave, pesos_clase: [0×9, 100], dentro_de_clase: {}, justificado: false, motivo: "No hay planes generados para este plazo: generalos desde Planes.", origen: "sin_datos"}`. Compra: solo `LIQUIDEZ` 100 %. **Nunca** se cae a la asignación estratégica en una clave de plazo (falla H7).

**4.7 I13.** Con ajustes vacíos, `pesosPorClase` tiene que coincidir con `plan.pesos_clase` en las 10 clases (±0,01 pp), y `pesosPorClase.liquidez` con `pesos_clase.liquidez`. Si no, hay una clase perdida (el test lo atrapa). Con ajustes o recortes, la diferencia vive en `recortes`/`recortesDetalle` y se muestra: no se esconde en liquidez.

## 5. Redondeos y tolerancias

- `filas[].peso` y `estrategico`: sin redondear (doble). Paridad con `toBeCloseTo(.., 9)` o `abs < 1e-9`.
- `pesosPorClase`: 2 decimales. Python redondea con `round(x, 2)` (mitad al par); JS `Math.round(x*100)/100` (mitad hacia arriba): difieren solo en empates exactos. Comparar con tolerancia `0.011`, igual que `_TOLERANCIA_PESO = 0.01` de la aprobación. En los vectores `salida.pesosPorClase` ya viene redondeado por Python.
- `recortes` (textos): informativos. La paridad se afirma sobre `recortesDetalle` (tipos, `objetivo`, `pedido_pp`, `aplicado_pp`, `limite`, `grupo`; tolerancia 1e-9) y sobre la cantidad de `recortes`.
- Tipos nuevos de `recortesDetalle.tipo`: `sin_instrumento`, `plan_no_justificado`, `max_deuda_tesoro` (hay que agregarlos a la unión TS; `banda_clase`, `banda_instrumento`, `max_por_instrumento`, `max_por_tema` y `fuera_de_cartera` ya existen).
- Piso real contra el esperado de la pantalla: 1e-6; contra el esperado de los vectores: 1e-9.

## 6. Vectores de paridad (formato)

`exportar_vectores_motor.py` ahora genera 8 archivos (los 6 de antes **no cambiaron**, byte a byte):

- `decision_plazo.json`: 500 casos `{entrada: {plan: {clave, pesos_clase | null, dentro_de_clase, justificado}, limites: {max_deuda_tesoro_ar, max_por_instrumento, max_por_tema, min_liquidez, banda_clase_pp, banda_instrumento_pp}, ajustes: [{objetivo, delta_pp, motivo, grupo}]}, salida: {filas, recortes, recortesDetalle, pesosPorClase}}`.
  Se llama `filasDesdePlan(entrada.plan, {limites: entrada.limites}, entrada.ajustes)` y se compara. Cubre: reparto sin normalizar, clases sin vehículo (175 recortes), ajustes en banda y recortados, ticker y clase, objetivos inexistentes (70), plan no justificado (154), topes por instrumento / tema / Tesoro, `pesos_clase = null` (35), liquidez mínima 5 y 10.
- `decision_plazo_caso1.json`: ejemplo trabajado (no 500 vectores): `{perfil, bonos, letras, precios, aporte, casos: {caso1_cinco_claves, caso2_piso_sin_cumplir, caso2e_sin_caucion}}`, cada caso con `planes` (el `ctx.planes` completo) y `filas` (lo que tiene que dar `filasDesdePlan` sin ajustes en cada clave de plazo, tabla 1.5 del Economista). Sirve para el test de pantalla/servidor del lado cliente: `recalcular({…ctx, planes}, {horizonte: clave, ajustes: []}).pesosPorClase` = `planes[clave].pesos_clase`, y 4 claves de plazo con compras distintas entre sí.

El paquete inventado sale de `codigo/tests/datos_sinteticos/paquete_g23.py` (EJEMPLO INVENTADO: `XB01`, `LT03`, `ACC_AR_1`, la liquidez es el ticker `LIQUIDEZ`).

## 7. Aprobación (`POST /api/v1/decidir/aprobaciones`)

- `entrada.horizonte` tiene que ser una de las cinco claves; otra cosa (`"moderado"`, `"alto"`, `"alto_12"`, vacío) responde **422** `validacion` con `campos.horizonte`. El servidor recalcula con exactamente esa clave: para `largo` con `construir_detallado`, para las de plazo con `filas_desde_plan` (mismo algoritmo de §4) sobre `ctx.planes[clave]` que él mismo arma. Sin plan para la clave: liquidez 100 % (§4.6).
- `resultado` (oficial) suma `horizonte`, `justificado` y `motivo_plan`; `infracciones` suma los controles de piso y CVaR de §3.5.
- El cliente tiene que mandar `resultado_cliente.compras`, `liquidez`, `pesos_por_clase`, `filas` calculados por el mismo camino: si difieren más que la tolerancia, `409 resultado_distinto` (como hoy).
- El plan que se sigue tras aprobar es el de la clave (`moderado_3` → plan `moderado` a 3 meses; antes se guardaba siempre a 6). Un plan de refugio (`justificado = false`) en un plazo **no** se sigue como plan: la decisión queda aprobada y el motivo dice «no está justificado hoy». `largo` se sigue a 12 meses aunque esté rotulado.

## 8. Notas de interfaz que dependen de estos campos (O7 a O13)

- O7: si `mundo = "dolares"`, «por encima de la inflación» dice «estimado, sin inflación histórica» y no se afirma el piso.
- O8: nunca «garantizado» para una letra: el resultado en pesos está fijado, el real depende de la inflación efectiva. Mostrar `calendario` («al vencer, pasalo a caución»). Un reparto con mucha liquidez a 3 meses se explica en una frase (el premio por riesgo a 3 meses no cubre el costo ni el CVaR).
- O9: los rendimientos de las clases ya incluyen costos estimados del modelo: «Costo con <broker>» no se resta de «Ganancia esperada» de nuevo. Pendiente aparte: `aplicacion_costos._MAPA_CLASE_COSTO` no tiene `dolares`, así que un tramo de `DOLARES` se costea como `cedear` en vez de `dolar_mep` (afecta solo a planes que compran dólares, p. ej. `moderado_6` de la base de prueba). No se tocó para no mover los vectores de rebalanceo; queda como decisión.
- O11: mostrar `procedencia.fecha_paquete`; avisar si pasaron más de 7 días (propuesta del Economista).
- O12: «espera ganarle a la inflación», nunca «le gana» ni «sin riesgo de perder».
- O13: el rendimiento de quedarse en liquidez es `real.por_clase[9]` (índice de `liquidez`); sobre eso, el aporte extra de animarse al plan es `esperado - real.por_clase[9]`.
- El esperado no es verde ni rojo: lleva signo (G24).
- El selector de riesgo (moderado/alto) no aplica a `largo`: con `largo` cambiar el riesgo no cambia nada y la pantalla dice «sigue tu asignación estratégica».
