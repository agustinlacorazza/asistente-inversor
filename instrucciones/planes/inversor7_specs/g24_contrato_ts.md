# G24 · Contrato para el motor TypeScript (ganancia esperada y varios brokers)

Lo escribe el Dev backend. Lo que manda es el código de Python y los vectores; este documento dice qué espejar y dónde.
Alcance: `interfaz/src/motor/` (motor), no la pantalla. Casos de prueba del Economista: `g24_casos_economista.md`.
Todo dato de ejemplo de los tests es **EJEMPLO INVENTADO**.

## 0. Dónde está cada cosa en Python (lo que se espeja)

| Python | TypeScript a escribir |
|---|---|
| `dominio/planes/ganancia.py::evaluar_contra_inflacion` | `evaluarContraInflacion` (`riesgo.ts`), ampliada con p10, p90, `rangoEstimado`, `fuente`, `liquidez` |
| `dominio/planes/ganancia.py::pesos_de_compra` | `pesosDeCompra` |
| `dominio/planes/ganancia.py::ganancia_esperada` | `gananciaEsperada` |
| `dominio/costos/tarifas.py` (`resolver_arancel`, `tramo_menor_volumen`) y `calculo.py::_arancel_efectivo` | `costos.ts` (precedencia por campo y tramos) |
| `dominio/costos/comparar_brokers.py` (`normalizar_seleccion`, `costo_de_broker`, `comparar_brokers`) | `costos.ts` / nuevo `brokers.ts` |
| `dominio/cartera/compras_multibroker.py::compras_multibroker` | `comprasMultibroker`; `recalcular` lo usa en vez de `comprasConModo` directo |
| `aplicacion/aprobacion_decision.py` | no se espeja: es el recálculo oficial; el cliente manda `broker_elegido` y `ganancia_ars` y tienen que coincidir (`ganancia` ± 1 peso) |

Vectores nuevos en `interfaz/src/motor/__vectores__/` (se generan con `uv run python scripts/exportar_vectores_motor.py`):

- `ganancia.json` (500): `entrada = {escenarios:{R,p}, w, real, fuente, aporte, plazoMeses, justificado}`,
  `salida = {contraInflacion, ganancia}`. `w` en puntos porcentuales; `real` con las claves del contexto
  (`por_clase`, `inflacion`, `dolar`, `supuesto`, `en_pesos_reales`: **en el contexto siguen en snake_case**, no se renombran).
- `compras_brokers.json` (500): `entrada = {modo, filas, aporte, precios, lotes, tenencias, brokers, principal, planes,
  planDefecto, catalogoCostos, comisionesPropias, tarifario, umbralRebalanceoPp}`, `salida` = el resultado de
  `comprasMultibroker` (sección 4) más `pesosDeCompra` y `motivoPesosDeCompra`.
- `g24_caso_economista.json`: el fixture del Economista (catálogo `BRK_A/B/C/S`, aporte 1.000.000, principal `BRK_B`) sobre
  las cinco claves del plan de G23 (los planes y el perfil son los de `decision_plazo_caso1.json`), con `brokers =
  [BRK_A, BRK_B, BRK_S]` y `brokers = []`. Con `alto_3` y `alto_6` todo da «s/d» a propósito: el fixture del Economista no
  tiene tarifa de `acciones_ar` ni de `cripto` (mapea a `cedear`; las acciones argentinas no están) y un broker con una
  línea sin tarifa es «s/d» entero.
- `rebalanceo.json` **cambia** en una línea: con `broker = null` o sin catálogo, `costoTotal` es `null` (antes `"0.00"`).
  El motor TS actual da `0` ahí: hay que corregirlo (OG-4 d). Hasta entonces `npx vitest run src/motor` falla en ese vector.

Las claves de salida de los vectores nuevos son camelCase (el script convierte `snake_case`); los **valores** (ids de broker,
códigos de motivo, `modo`, `procedencia`, `comparacion`...) no se tocan y son exactamente los de abajo.

## 1. Redondeo (todo igual que en Python)

- `Dec` de `motor/decimal.ts`, `ROUND_HALF_EVEN`.
- Una fracción (`number`) entra a `Dec` con `toFixed(8)` (equivale a `Decimal(f"{x:.8f}")`). Ganancia, p10, p90, nominal,
  solo inflación y liquidez se calculan **siempre desde las fracciones sin redondear** (`aporte × fracción`), nunca desde otro
  monto ya redondeado.
- Pesos **enteros** (mitad al par): 2,5 → 2; 3,5 → 4; −2,5 → −2. Se devuelven `number` enteros; un cero **nunca** lleva signo
  (normalizá `-0` a `0`: `Object.is(x, -0) ? 0 : x`). Python devuelve `int`, así que `-0` no existe.
- Costos: centavos por línea (`q2`), total = suma de líneas ya redondeadas; cadenas con 2 decimales (`"4431.02"`).
  `pctAporte` = total / aporte × 100 a 2 decimales (mitad al par) en cadena (`"0.44"`); un costo > 0 que da `"0.00"` lo
  muestra la pantalla como «menos de 0,01 %».
- Pesos de la compra (puntos porcentuales): `monto / aporte × 100` a **6 decimales** (mitad al par) por clase; la liquidez es
  `100 − Σ(clases no líquidas)`; se devuelven como `number`.

## 2. `ResultadoReal` ampliado (OG-2)

```ts
interface ResultadoReal {
  esperado: number;         // real, sobre la inflación del plazo (igual que hoy)
  probPerder: number;
  inflacion: number | null; // ahora puede ser null (macro sin inflación)
  supuesto: string | null;
  enPesosReales: boolean;
  p10: number;              // NUEVO: fracción real del aporte
  p90: number;              // NUEVO
  rangoEstimado: boolean;   // NUEVO: true en el mundo en dólares (rango desplazado)
  fuente: string | null;    // NUEVO: ctx.planes[clave].procedencia.fuente_inflacion («REM del BCRA…»), NO el `supuesto`
  liquidez: number | null;  // NUEVO: real.por_clase[índice de "liquidez"]
}
```

Algoritmo `evaluarContraInflacion(escenarios, wPp, real, esperadoUsd?, fuente)` (`wPp` en pp; `fracciones = wPp / 100`):

1. `r = rendimientos(R, fracciones)`; `m = metricas(r, p)` (las mismas p10/p90 con percentil discreto que `riesgo`).
2. `liquidez = real.por_clase[9]` o `null` si no hay.
3. Si `real.en_pesos_reales`: `esperado = m.esperado`, `probPerder = m.probPerdida` (Σp con `r < 0`), `p10 = m.p10`,
   `p90 = m.p90`, `rangoEstimado = false`, `enPesosReales = true`.
4. Si no (mundo en dólares): `esperado = Σ fracciones[k] × real.por_clase[k]`; `usd = esperadoUsd ?? m.esperado`;
   `desplazamiento = esperado − usd`; `probPerder = Σ p[i]` con `r[i] − usd + esperado < 0`;
   `p10 = m.p10 + desplazamiento`; `p90 = m.p90 + desplazamiento`; `rangoEstimado = true`; `enPesosReales = false`.
5. `inflacion = real.inflacion` (puede ser `null`), `supuesto = real.supuesto`.

`ResultadoDecision.contraInflacion` sigue siendo la medida con los pesos **objetivo** (tarjeta «Rendimiento real esperado»);
la ganancia usa **otra** evaluación con los pesos de la compra (sección 3).

## 3. Ganancia esperada

### 3.1 `pesosDeCompra(items, filas, aporte) → { pesos: number[] | null, motivo: string | null }`

Orden de clases = `CLASES_RIESGO` (10).

1. `aporte <= 0` → `{null, "sin_aporte"}`.
2. `claseDeTk[ticker]` = `"liquidez"` si `ticker === "LIQUIDEZ"`, si no `fila.clase`.
3. Por cada item de la **lista final** (`compras.compras`) con `abs(monto) > 0`: si `lado === "venta"` →
   `{null, "rebalanceo_con_ventas"}`. Si el ticker es `LIQUIDEZ`, se salta. Si no tiene clase → `{null, "sin_pesos_de_compra"}`.
   Se acumula `monto` por clase.
4. `peso[c] = round6(monto[c] / aporte × 100)`; se descarta lo acumulado en `"liquidez"` (no hay: se saltó).
   `liquidez = 100 − Σ peso`; si es negativo → `{null, "sin_pesos_de_compra"}`.
5. Devuelve el vector de 10 pesos (0 en las clases sin compra).

Esto es OG-1: caso G1-g (el aporte entero a liquidez rinde 3.000, no los 11.500 del objetivo).

### 3.2 `gananciaEsperada(aporte, contra, { plazoMeses, justificado = true, motivoSd?, fechaPaquete? })`

`contra` = `ResultadoReal` medido con `pesosDeCompra`, o `null` si `pesosDeCompra` dio `null` o faltan `escenarios` o `real` del
plan. `plazoMeses = ctx.planes[clave].meses`; `fechaPaquete = ctx.planes[clave].procedencia.fecha_paquete`;
`justificado = ctx.planes[clave].justificado`.

Salida (`estado: "sd"`):

```ts
{ estado: "sd"; motivo: Motivo; motivoTexto: string; aporteArs: string | null; plazoMeses: number | null }
```

Motivos (códigos fijos): `sin_aporte`, `sin_plan`, `sin_inflacion_esperada`, `sin_escenarios`, `dato_no_finito`,
`rebalanceo_con_ventas`, `sin_pesos_de_compra`. El texto final es de `textos/` (el de Python es solo respaldo).

Orden de decisión:

1. `aporte` vacío / `null` / no numérico / `<= 0` → `sd` `sin_aporte` (con `aporteArs: null`). **Nunca `$ 0`**.
2. `contra === null` → `sd` con `motivoSd` si viene, si no `sin_plan` cuando `plazoMeses == null`, si no `sin_escenarios`.
3. Si `esperado` no es finito, o `inflacion`, `p10`, `p90` o `liquidez` están **presentes** y no son finitos → `sd`
   `dato_no_finito`. (Ausente = `null`, no es lo mismo que `NaN`.)
4. Si `inflacion` es `null` y el mundo **no** es de pesos reales → `sd` `sin_inflacion_esperada`. En pesos reales sigue sin
   nominal (decisión V5-113).

Salida (`estado: "ok"`), con `E = Dec(esperado.toFixed(8))`, `A = Dec(aporte)`:

```ts
{
  estado: "ok"; motivo: null; motivoTexto: null;
  aporteArs: string;                   // A con 2 decimales
  plazoMeses: number | null;
  gananciaArs: number;                 // pesos(A × E)
  titulo: "ganancia" | "resultado";    // "ganancia" solo si gananciaArs > 0 Y justificado; si no "resultado" (I-G7)
  comparacion: "por_encima" | "por_debajo" | "igual"; // según gananciaArs ya redondeada (> 0, < 0, = 0)
  tono: "neutral";                     // siempre: sin verde ni rojo
  esperado: number;                    // la fracción cruda
  rango: { p10Ars: number; p90Ars: number; estimado: boolean } | null;  // null si p10 o p90 son null
  promedioFueraDeRango: boolean;       // rango existe y (esperado < p10 || esperado > p90) con los floats crudos
  nominal: { gananciaArs: number; p10Ars: number | null; p90Ars: number | null } | null; // null si inflacion es null
  soloInflacionArs: number | null;     // pesos(A × I)
  inflacion: number | null;
  fuenteInflacion: string | null;      // contra.fuente
  supuesto: string | null;
  liquidez: { solaArs: number; repartoSumaArs: number } | null; // null si liquidez es null
  fechaPaquete: string | null;
  justificado: boolean;
  baseDePesos: "compra";
}
```

Fórmulas (`I = Dec(inflacion.toFixed(8))`, `D10/D90 = Dec(p.toFixed(8))`, `L = Dec(liquidez.toFixed(8))`,
`pesos(x)` = redondeo a entero, mitad al par, sin `-0`):

```
gananciaArs   = pesos(A × E)
rango.p10Ars  = pesos(A × D10);  rango.p90Ars = pesos(A × D90)
nominal(x)    = pesos(A × ((1 + x) × (1 + I) − 1))        // x = E, D10, D90
soloInflacion = pesos(A × I)
liquidez.solaArs        = pesos(A × L)
liquidez.repartoSumaArs = pesos(A × (E − L))               // E − L en Dec, no en float
```

Valores a reproducir (g24_casos_economista §1): G1-a (1.000.000; 0,0057; −0,0130; 0,01505; 0,061208; liq 0,0030) →
5.700; rango −13.000 / 15.050; nominal 67.257 (47.412 / 77.179); solo inflación 61.208; liquidez 3.000 y 2.700.
G1-b, G1-c, G1-d, la tabla de redondeo 1.7 y G1-f están como tests en
`codigo/tests/unidad/test_g24_ganancia_y_brokers.py` (`TestGananciaEsperada`) y salen de `ganancia.json`.

Qué no es parte de este contrato (lo hace la pantalla): los textos, «menos de 0,01 %», el signo `+`/`−` (U+2212) y el
`aria-label`. La ganancia en pesos **no va a la IA**.

## 4. Varios brokers

### 4.1 Entrada

`EntradaDecision.broker: string | null` → `brokers: string[]` (vacío = todos). `planBroker` se mantiene como plan por
defecto; el plan de cada broker sale de `ctx.comisiones.planes[broker] ?? planBroker ?? "estandar"`.
`ctx.comisiones` suma opcionalmente `tarifario: FilaTarifa[]` (lo entrega G25; hoy no viene y se trata como `[]`).
El servidor acepta todavía el `broker` suelto de antes como `brokers: [broker]`.

La aprobación manda en `entrada`: `brokers` (la selección tal cual la eligió la persona) y en `resultado_cliente`:
`broker_elegido` (opcional) y `ganancia_ars` (opcional); si vienen, tienen que coincidir con Python (la ganancia ± 1 peso).

`huellaEntrada` usa `brokers` **normalizado** (4.2), no el orden de los clics ni `todos` expandido distinto: `[]`, la lista
completa y cualquier permutación dan la misma huella (I-C6). La preferencia guarda la palabra `"todos"`, no la lista
expandida (se agrega un broker al catálogo y «Todos» lo incluye).

### 4.2 `normalizarSeleccion(pedido, idsCatalogo)` → `{ ids, todos, ignorados, sinReconocidos }`

`idsCatalogo` = claves de `catalogo.brokers` **en su orden** (único). `pedido` puede ser `null`, `"todos"` o lista.

1. Lista vacía, `null` o que contiene `"todos"` → `ids = catálogo completo`, `todos = true`.
2. Los ids que no están en el catálogo se ignoran (`ignorados`, sin repetidos). Si no queda ninguno →
   `ids = catálogo`, `todos = true`, `sinReconocidos = true` (la pantalla lo avisa).
3. Si queda alguno: `ids` = los elegidos **en el orden del catálogo**, sin repetidos; `todos` = `ids` igual al catálogo.

### 4.3 `costoDeBroker(items, claseCostoDeTk, aporte, broker, plan, catalogo, propias, tarifario)`

Para cada item de la lista **base** (sin `LIQUIDEZ`, con `abs(monto) > 0`; `lado` por item, por defecto `"compra"`),
`costoOperacion(abs(monto), broker, plan, claseCosto(ticker), lado, …)` con la precedencia de 4.4. `claseCosto` =
`MAPA_CLASE_COSTO[fila.clase]` (por defecto `cedear`).

- Si **alguna** línea no tiene total → el broker entero es `s/d`: `totalArs/pctAporte/procedencia/fechaTarifa/
  procedenciaTexto/soloComisionesArs = null`, `incierto = false`, `lineas = []`, `avisos = []`, `motivoSd` = el motivo de la
  **primera** línea sin tarifa (ej. «BRK_S: falta comisión de cedear en el catálogo.»). Un costo parcial nunca compite.
- Si no: `totalArs` = suma de líneas (`q2`), `incierto` = alguna línea incierta, `soloComisionesArs` = suma de las
  comisiones, `pctAporte` (sección 1) o `null` si `aporte <= 0`, `lineas[]` con
  `{ticker, lado, clase, monto, comision, derechos, iva, total, minimoActuo, incierto}` (cadenas con 2 decimales).
- `procedencia`: el origen de la **comisión** de cada línea (`propia`, `tarifario` o `catalogo`; el método `comision_propia`
  es `propia`, `tarifario` y `tarifario_tramo` son `tarifario`, cualquier otro es `catalogo`). Un solo origen →
  ese; varios → `"mixta"`; ninguna línea → `null`.
- `fechaTarifa` = la **más vieja** de las fechas (`desde` de las propias, `fecha` del tarifario) o `null`.
  `procedenciaTexto`: propia → «Cargada por vos el <desde>»; tarifario → «Tarifario de <nombre> al dd/mm/aaaa»;
  catálogo → «Catálogo de comisiones de <nombre>»; mixta → «Varias fuentes (<nombre>)».
- `avisos`: los códigos de las líneas (`tramos_no_decrecientes`, `tramos_sin_desde`), sin repetidos.

### 4.4 Precedencia de la tarifa por campo (B5) y tramos

`resolverArancel(base, capas, broker, plan, clase)`:

1. `arancel = {...base}` (el catálogo, `comisiones.json`). Si `base.comision_tramos` es una lista no vacía y
   `base.comision_pct == null`, se resuelve con 3.
2. Se aplican las capas de **menor a mayor** precedencia: primero `tarifario`, después `propias` (la última pisa). Dentro de
   una capa, la última fila de un campo gana. Solo filas con el mismo `broker`, `plan` y `clase`.
3. Una fila con `valor == null` **no pisa** (cambio respecto de antes: un `null` propio ya no anula al tarifario).
4. `campo === "comision_tramos"`: `comision_pct` = el tramo con el **`desde` más chico** (sin importar el orden en que
   llegaron); con más de un tramo y alguno sin `desde` → `comision_pct = null` y `tramos_aviso = "tramos_sin_desde"` (el
   motivo `s/d` pasa a ser «<broker>: los tramos de comisión de <clase> no dicen desde qué volumen rige cada uno.»); un solo
   tramo sin `desde` vale. Si un tramo de mayor volumen tiene un porcentaje **mayor** que el anterior →
   `tramos_aviso = "tramos_no_decrecientes"` (se usa igual el primero).
5. Procedencia por campo: `propia` → `Cargada por vos` (referencia «Cargada por vos el <desde>»); `tarifario` → «Tarifario
   de <nombre> al dd/mm/aaaa»; el resto, la del catálogo.

### 4.5 `compararBrokers(items, claseCostoDeTk, aporte, seleccion, {principal, planes, planDefecto, catalogo, propias, tarifario})`

1. `filas = seleccion.ids.map(costoDeBroker)`.
2. **Orden** (determinista, no depende de la selección): `(sinTotal, total, principal primero, índice en el catálogo, id)`.
   Los `s/d` van al final. El primero con total es el elegido.
3. `hayOperaciones` = algún item que no es `LIQUIDEZ` con `abs(monto) > 0`.
4. `brokerElegido` = `null` si no hay operaciones o no hay ninguno con total; si no, el primero de la lista ordenada.
   `empatados` = los ids con el mismo total mínimo (en ese orden). `elegidoIncierto` = `incierto` del elegido.
   `sinDato` = ids con total `null` (en el orden de la lista ordenada).
5. `modo`:
   - sin operaciones → `"sin_operaciones"` (todos dan `0.00`, no hay elegido, el texto es «No hay operaciones para costear»);
   - ninguno con dato → `"ninguno"` («Costo estimado: s/d. Cargá tu comisión en Configuración»);
   - un solo broker elegido → `"unico"` («Costo en X»);
   - varios elegidos pero **un solo** con dato → `"entre_los_que_tienen_tarifa"` («El más barato entre los que tienen
     tarifa: X. Sin dato: …»; **no** se dice «Conviene operar en»);
   - al menos **dos** con dato → `"conviene"` («Conviene operar en X…»; los `s/d` se listan aparte con su motivo).
6. `contraPrincipal` = `{principal, estado, diferenciaArs, diferenciaPp}`:
   `no_aplica` (sin principal; o no hay elegido), `no_elegido` (el principal no está en la selección), `sin_dato`
   (el principal es `s/d`: no se inventa diferencia), `es_el_elegido` (diferencia `"0.00"`), `mismo_costo` (empató con el
   elegido: `"0.00"`), `mas_caro` (`diferenciaArs` = total del principal − total del elegido, 2 decimales;
   `diferenciaPp` = diferencia / aporte × 100 a 2 decimales).
7. `incluyeCaucion = false` siempre (OG-6: la tabla dice «no incluye caución»).

Salida: `{ brokers, todos, ignorados, sinReconocidos, costosPorBroker, brokerElegido, elegidoIncierto, empatados, sinDato,
modo, contraPrincipal, incluyeCaucion }`. `costosPorBroker[i]` = `{broker, nombre, plan, totalArs, pctAporte, incierto,
motivoSd, procedencia, fechaTarifa, procedenciaTexto, soloComisionesArs, lineas, avisos}`.

### 4.6 `comprasMultibroker(modo, filas, aporte, precios, {brokers, principal, planes, planDefecto, catalogoCostos,
comisionesPropias, tarifario, lotes, tenencias, umbralRebalanceoPp})`

1. `base = comprasConModo(modo, filas, aporte, precios, {broker: null, …})` — la lista **base, sin costos de broker**. Es una
   sola para todos (OG-4 a, C-3).
2. `seleccion = normalizarSeleccion(brokers, idsDelCatalogo)`.
3. `comparacion = compararBrokers(base.compras, claseCostoDeTk, aporte, seleccion, …)`.
4. Si `comparacion.brokerElegido == null` → `compras = base` (sin descontar nada; `costoTotal = null`).
   Si no → `compras = comprasConModo(…, {broker: elegido, plan: planes[elegido] ?? planDefecto})` (la misma compra descontando
   **sus** costos de la liquidez; puede recortar lotes si la liquidez no alcanza).
5. Devuelve `{...comparacion, compras}`. Los costos por broker salen de la lista **base**; si hubo recorte de lotes,
   `compras.costoTotal` puede diferir un poco de `costosPorBroker[elegido].totalArs`.

### 4.7 `comprasConModo`

Un solo cambio: con `broker` vacío o sin catálogo (`evaluarCostosLista`) el total es `null` (antes `0`), así que
`costoTotal` es `null` y la pantalla dice «s/d», nunca `$ 0` (OG-4 d). `comprasConModo` además recibe `tarifario` y se lo pasa
a `costoOperacion`.

## 5. `ResultadoDecision` (cliente) — qué suma

```ts
interface ResultadoDecision {
  // ...lo de hoy, y:
  pesosDeCompra: number[] | null;      // 3.1
  motivoPesosDeCompra: string | null;
  ganancia: GananciaEsperada;          // 3.2
  // 4.5 y 4.6, aplanado:
  brokers: string[]; brokersTodos: boolean; brokersIgnorados: string[]; brokersSinReconocidos: boolean;
  costosPorBroker: CostoPorBroker[]; brokerElegido: string | null; brokerElegidoIncierto: boolean;
  brokersEmpatados: string[]; brokersSinDato: string[]; brokersModo: Modo; contraPrincipal: ContraPrincipal;
}
```

(El servidor devuelve estos campos en `resultado` de la aprobación en `snake_case`: `ganancia`, `pesos_de_compra`, `brokers`,
`brokers_todos`, `costos_por_broker`, `broker_elegido`, `broker_elegido_incierto`, `brokers_empatados`, `brokers_sin_dato`,
`brokers_modo`, `contra_principal`; con las mismas claves internas en `snake_case`.)

La aprobación debe enviar `brokers` en `entrada`, y `broker_elegido` y `ganancia_ars` en `resultado_cliente`.

## 6. Tarjetas que consumen esto (resumen para la pantalla)

- Tarjeta 5 «Costo con X»: `costosPorBroker[brokerElegido]` (`totalArs`, `pctAporte`, `procedencia`, `fechaTarifa`,
  `incierto`); sin elegido → «Costo estimado» con `s/d` y el motivo. «Es el más barato» solo en modo `conviene`.
- «Comparar brokers»: la tabla sale de `costosPorBroker` en ese orden; los `s/d` sin costo ni porcentaje y con `motivoSd`.
- Globo de ganancia: `rango` (con «estimado» si `estimado`), `nominal`, `soloInflacionArs`, `fuenteInflacion`, `liquidez`,
  y «el promedio queda fuera del rango…» si `promedioFueraDeRango`.

## 7. Preferencia

`decidir_brokers`: `"todos"` o lista de ids (`PUT /api/v1/preferencias/decidir_brokers`; 422 si no es una de las dos).
Se guarda `"todos"` mientras la persona deje «Todos»; el valor inicial es `perfil.brokers.seleccionados`, y si está vacío,
«Todos». No modifica el perfil.

## 8. Pendientes que no son de esta etapa

- B4 (validación 0–3 %, cambio de más de 50 %, antigüedad 30/180 días, guardas de escala): G25, con reloj inyectado.
- OG-5 (derechos de mercado `null`): decisión V5-111, queda para G25. Hasta entonces casi todo broker es `s/d`.
- OG-6 (caución en el costo) y OG-7 (costos del modelo): solo texto.
