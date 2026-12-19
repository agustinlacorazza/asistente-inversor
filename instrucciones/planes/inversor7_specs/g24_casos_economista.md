# G24 y G25 · Casos de prueba del Economista (ganancia esperada, costos con varios brokers, validación de tarifas)

Alcance: secciones D, B4, B5 y B6 de `inversor7_fuentes_brokers_decidir_y_diseno.md` y puntos de control G24 y G25 de
`prompt_equipo_inversor7.md`. Leí el código (no corrí nada): `interfaz/src/motor/index.ts`, `riesgo.ts`
(`evaluarContraInflacion`, `RealPlan`, `ResultadoReal`), `costos.ts`, `rebalanceo.ts` (`evaluarCostosLista`,
`comprasConModo`), `dominio/costos/{calculo,aplicacion_costos,modelos}.py`, `aplicacion/contexto_decision.py`,
`aplicacion/corrida_mensual.py` (`_armar_costos_ia`), `dominio/planes/real.py` y `config/comisiones.json`.

Todo lo marcado **EJEMPLO INVENTADO** es dato sintético para pruebas: no es dato de mercado ni de la persona. Los brokers
`BRK_A`, `BRK_B`, `BRK_C`, `BRK_S`, `BRK_T` y los tickers `SPY`, `QQQ`, `LT03`, `XB01` se usan solo como etiquetas de
fixture. La aritmética está hecha a mano y revisada; si un valor no da en la corrida, primero sospechá del código y, si
no, avisá al Economista antes de cambiar el valor esperado.

## 0. Convenciones y reglas de redondeo

- **Todo rendimiento es real, en pesos argentinos, sobre la inflación esperada del plazo** (REM del BCRA, el mismo
  `macro[clave].inflacion` que usa el plan). «Nominal» se dice siempre explícito y va solo en el globo.
- **Plazo** = el del plan elegido: `largo` 12, `moderado_3` y `alto_3` 3, `moderado_6` y `alto_6` 6 meses. El texto
  «en N meses» sale de ahí, no de otra cosa.
- **Moneda**: pesos. Aporte = `aporteArs`. Nunca dólares en esta tarjeta.
- **Redondeo** (igual en Python `Decimal` y TS `Dec`, `ROUND_HALF_EVEN`, el mismo que ya usan los costos):
  - Ganancia, p10 y p90 y sus equivalentes nominales: **a pesos enteros**, calculados siempre desde la fracción sin redondear
    (`aporte × fracción`), nunca desde otro monto ya redondeado. La fracción (un `number`) entra a `Dec` con `toFixed(8)`.
  - Si el valor redondeado es 0 se muestra `$ 0` sin signo: nunca `−$ 0` ni `+$ 0`.
  - Empates en .5: mitad al par (2,5 → 2; 3,5 → 4; −2,5 → −2).
  - Costos: a centavos por línea (`q2`, como hoy), total = suma de líneas ya redondeadas. Porcentaje del aporte con 2
    decimales, mitad al par, calculado sobre el total sin redondear. Un costo > 0 que da `0,00 %` se muestra «menos de 0,01 %».
  - Inflación en el texto con 2 decimales («6,12 %»).
- **Signo**: menos de verdad (`−`, U+2212, como ya muestra la interfaz), `+` explícito en positivos de esta tarjeta. El signo
  y la palabra dicen si es ganancia o pérdida. **Color siempre neutro** para un esperado, positivo, negativo o cero.
  `aria-label` en palabras: «ganancia esperada de 5.700 pesos» / «resultado esperado de menos 2.600 pesos».
- Tolerancias: fixture exacto al peso (los valores de abajo no tienen empates en .5); con datos reales, ±1 peso entre
  Python y TS. Costos: igualdad exacta de centavos y de las cadenas.
- Valores del fixture de planes: los mismos de `g23_casos_economista.md` §1 (inflación 3 m 6,1208 %, 6 m 12,6162 %, 12 m
  26,8242 %), para que una sola fixture sirva a G23 y G24.

## 1. Ganancia esperada

### 1.1 Fórmula

```
ganancia_real_pesos      = aporte × esperado_real                 (pesos de hoy, por encima de la inflación)
p10_pesos, p90_pesos     = aporte × p10_real, aporte × p90_real   (rango del 80 % de los escenarios del modelo)
nominal(x)               = aporte × ((1 + x) × (1 + inflacion_plazo) − 1)   (pesos del día final del plazo)
sobre_liquidez_pesos     = aporte × (esperado_real_plan − esperado_real_liquidez)
```

Identidad que se prueba: `nominal(esperado) = aporte × inflación + ganancia_real × (1 + inflación)`, es decir, la parte que
solo mantiene el poder de compra más la ganancia real llevada a pesos del final.

De dónde sale cada insumo (esto es lo que hoy NO está en el contrato y hay que agregar, ver OG-2):

| Insumo | Mundo `enPesosReales = true` | Mundo `enPesosReales = false` (escenarios en dólares) |
|---|---|---|
| `esperado_real` | `contraInflacion.esperado` (media de los escenarios reales) | `contraInflacion.esperado` (`Σ w·por_clase`) |
| `p10_real`, `p90_real` | `riesgo.p10`, `riesgo.p90` (ya son reales) | `riesgo.p10/p90 + (esperado_real − riesgo.esperado)` (el mismo desplazamiento que ya usa `probPerder`); se rotula **estimado** |
| `inflacion` | `real.inflacion` | `real.inflacion` |
| `esperado_real_liquidez` | `real.por_clase[liquidez]` | `real.por_clase[liquidez]` |
| fuente de la inflación | `macro[clave].fuente` («REM del BCRA…»), no el campo `supuesto`, que habla del dólar | idem |

### 1.2 Caso G1-a · `moderado_3`, esperado positivo (EJEMPLO INVENTADO, aporte 1.000.000, fixture de G23)

Entrada: esperado 0,0057 · p10 −0,0130 · p90 0,01505 · inflación 3 m 0,061208 · liquidez 0,0030 · mundo reales.

| Salida | Valor esperado | Razonamiento |
|---|---|---|
| Titular | `+$ 5.700` | 1.000.000 × 0,0057. Real, pesos de hoy |
| Título | «Ganancia esperada» | esperado ≥ 0 |
| Secundaria | «en 3 meses, por encima de la inflación · promedio de los escenarios» | plazo del plan, no el de la pantalla |
| Rango (globo) | `−$ 13.000` a `+$ 15.050` | p10 y p90 reales; «rango del 80 % de los escenarios del modelo» |
| Nominal (globo) | `+$ 67.257` (de `+$ 47.412` a `+$ 77.179`) | (1,0057)(1,061208)−1 = 6,7257 %; p10: (0,987)(1,061208)−1; p90: (1,01505)(1,061208)−1 |
| De esos, solo inflación | `$ 61.208` | 1.000.000 × 0,061208. Comprueba la identidad: 61.208 + 5.700 × 1,061208 = 67.257 |
| Inflación y fuente | «6,12 % en 3 meses, REM del BCRA, <fecha del paquete>» | procedencia obligatoria |
| Sobre liquidez | liquidez sola `+$ 3.000`; el reparto suma `+$ 2.700` más | 1.000.000 × 0,0030 y × (0,0057 − 0,0030). Es la objeción O13 de G23 |

Prueba que tiene que fallar: titular `+$ 67.257` (nominal por real), `+$ 2.700` (restar la liquidez del titular), o rango
`p10/p90` en otro plazo.

### 1.3 Caso G1-b · `largo`, aporte distinto (EJEMPLO INVENTADO, aporte 500.000)

Entrada: esperado 0,0381 · p10 −0,0477 · p90 0,0810 · inflación 12 m 0,268242 · liquidez 12 m 0,0120.

| Salida | Valor esperado |
|---|---|
| Titular | `+$ 19.050` |
| Rango | `−$ 23.850` a `+$ 40.500` |
| Nominal | `+$ 158.281` (de `+$ 103.873` a `+$ 185.485`) |
| De esos, solo inflación | `$ 134.121` (500.000 × 0,268242); 134.121 + 19.050 × 1,268242 = 158.281 |
| Sobre liquidez | liquidez sola `+$ 6.000`; el reparto suma `+$ 13.050` más |
| Secundaria | «en 12 meses, …» |

### 1.4 Caso G1-c · esperado negativo, sin verde ni rojo (EJEMPLO INVENTADO, refugio de G23 §2, aporte 1.000.000)

Entrada: esperado −0,0026 · p10 −0,0050 · p90 −0,0014 · inflación 3 m 0,061208 · liquidez −0,0030 · `justificado = false`.

| Salida | Valor esperado | Razonamiento |
|---|---|---|
| Título | «Resultado esperado» | no se usa «ganancia» para algo que pierde contra la inflación |
| Titular | `−$ 2.600` | signo menos, tono neutro |
| Secundaria | «en 3 meses, por debajo de la inflación · promedio de los escenarios» | |
| Rango | `−$ 5.000` a `−$ 1.400` | todo el rango es negativo |
| Nominal | `+$ 58.449` (de `+$ 55.902` a `+$ 59.722`) | el nominal es **positivo** aunque el real sea negativo; el globo lo aclara: «tu plata crece en pesos, pero los precios suben más» |
| Sobre liquidez | liquidez sola `−$ 3.000`; el reparto suma `+$ 400` | el refugio (letra) le gana a la caución por 0,04 puntos |
| Tono | `neutral` (no `positivo`, no `negativo`) | prueba de componente: la clase CSS/tono es el mismo que en G1-a |

Variante G1-c2: esperado exactamente 0 (todo en liquidez con `mu_liq = 0`): titular `$ 0`, título «Resultado esperado»,
secundaria «igual que la inflación».

### 1.5 Caso G1-d · mundo en dólares, rango estimado (EJEMPLO INVENTADO, 6 meses, aporte 800.000)

Entrada: `enPesosReales = false`. `riesgo` (dólares): esperado 0,0300 · p10 −0,0400 · p90 0,0800. `contraInflacion.esperado`
0,0100. Inflación 6 m 0,126162.

| Salida | Valor esperado | Razonamiento |
|---|---|---|
| Titular | `+$ 8.000` | 800.000 × 0,0100 (el real, no el 0,0300 de dólares) |
| Rango | `−$ 48.000` a `+$ 48.000`, rotulado «estimado» | desplazamiento 0,0100 − 0,0300 = −0,0200: p10 −0,0600, p90 +0,0600 |
| Nominal | `+$ 109.939` (de `+$ 46.874` a `+$ 154.985`) | |
| Rótulo | «Estimación: sin inflación histórica el rango se desplaza con el promedio» | misma advertencia que ya muestra el motor |

Prueba que tiene que fallar: rango `−$ 32.000` a `+$ 64.000` (los percentiles en dólares sin desplazar: el promedio de la
tarjeta queda descentrado respecto de su propio rango).

### 1.6 Casos «s/d» (sin inflación y parientes)

| Caso | Entrada | Resultado esperado |
|---|---|---|
| G1-e1 | `contraInflacion = null` (falta la inflación esperada del plazo) | Titular `s/d`; secundaria «Sin inflación esperada para este plazo: no se puede medir contra la inflación». Sin rango, sin nominal, sin «ganancia». **No** se cae a `riesgo.esperado` (dólares) ni a un valor por defecto |
| G1-e2 | `real.inflacion = null` pero hay `por_clase` | `s/d` igual; el nominal no se calcula. Se puede mostrar el real si el mundo es reales, pero sin el equivalente nominal («nominal: s/d, sin inflación esperada») |
| G1-e3 | aporte vacío, `0` o negativo | `s/d`, «Ingresá un aporte». No `$ 0` (sería un dato falso) |
| G1-e4 | `ctx.planes[clave]` ausente (paquete sin generar) | `s/d`, «No hay plan generado para este plazo» (coherente con G23 caso 2f) |
| G1-e5 | un `NaN` o `Infinity` en `esperado`/`p10`/`p90` | `s/d`, y no se rompe la pantalla |
| G1-e6 | `p10`/`p90` ausentes pero `esperado` válido | titular válido; rango `s/d`; el globo lo dice |

### 1.7 Casos de redondeo (mundo reales, un solo instrumento, cualquier aporte)

| Aporte | esperado | Valor exacto | Se muestra | Regla |
|---|---|---|---|---|
| 1.000 | 0,0057 | 5,7 | `+$ 6` | redondeo normal |
| 500 | 0,0050 | 2,5 | `+$ 2` | mitad al par |
| 700 | 0,0050 | 3,5 | `+$ 4` | mitad al par |
| 500 | −0,0050 | −2,5 | `−$ 2` | mitad al par con signo |
| 1.000 | 0,0004 | 0,4 | `$ 0` | cero sin signo |
| 1.000 | −0,0004 | −0,4 | `$ 0` | nunca `−$ 0` |
| 25.000.000 | 0,0057 | 142.500 | `+$ 142.500` | aporte grande, sin notación científica |
| 1.000.000.000 | 0,0381 | 38.100.000 | `+$ 38.100.000` | `Dec`, sin pérdida de precisión |

### 1.8 Caso G1-f · el promedio fuera del rango (EJEMPLO INVENTADO, aporte 1.000.000)

Escenarios `p = [0,92; 0,08]`, `R = [−0,01; +0,15]`: esperado 0,0028, p10 = p90 = −0,01. Titular `+$ 2.800`, rango
`−$ 10.000` a `−$ 10.000`. La tarjeta no se rompe, no reordena ni oculta el rango, y el globo agrega «el promedio queda
fuera del rango porque pocos escenarios muy buenos lo suben». Esto prueba que no se asume `p10 ≤ esperado ≤ p90`. Lo único
que sí vale siempre es `p10 ≤ p90`.

### 1.9 Qué pasa con la liquidez (objeción O13 de G23, resuelta acá)

«Por encima de la inflación» **incluye lo que ya rinde quedarse en caución**: el reparto de `moderado_3` tiene 45 % en
liquidez y el esperado de 5.700 contiene 0,45 × 0,0030 × 1.000.000 = 1.350 que salen de la caución misma. Para no confundir:

1. El titular sigue siendo el esperado total sobre la inflación (es lo que pidió la persona y lo que mide el piso).
2. El globo, con el mismo peso visual que el rango, dice las dos cifras: «Solo quedándote en liquidez: +$ 3.000. Este
   reparto suma +$ 2.700 más.» Si la diferencia es negativa: «Este reparto rinde $ X menos que quedarte en liquidez».
   Si la liquidez sola da negativo (G1-c): «Quedarte en liquidez: −$ 3.000».
3. Nunca decir «ganás $ 5.700 por animarte»: la palabra es «por encima de la inflación», y «animarte» se mide con el
   incremental (+$ 2.700).
4. El rendimiento de la caución no es seguro ni fijo: el globo agrega «la tasa de caución cambia todos los días». Y la
   comisión de la caución no está descontada (OG-6).

### 1.10 Modos con tenencias (OG-1, BLOQUEA)

En `aislado` el aporte se reparte como `pesosPorClase`. En `rebalanceo_compra` y `rebalanceo_compra_venta` el aporte va
a lo que está por debajo del objetivo y el reparto de la compra **no** es `pesosPorClase`.

Caso G1-g (EJEMPLO INVENTADO, mundo reales, 2 clases para simplificar, aporte 1.000.000, objetivo 50 % renta variable
(mu real 0,0200) y 50 % liquidez (mu real 0,0030)). Tenencias: 4.000.000 en renta variable, 1.000.000 en liquidez (80/20,
renta variable sobrada). Con `rebalanceo_compra` los 1.000.000 van enteros a liquidez:

| Cálculo | Valor | Resultado |
|---|---|---|
| Incorrecto (pesos objetivo) | 1.000.000 × (0,5 × 0,0200 + 0,5 × 0,0030) | `+$ 11.500` |
| Correcto (pesos de la compra: 0 % renta variable, 100 % liquidez) | 1.000.000 × 0,0030 | `+$ 3.000` |

Regla: la ganancia es del **aporte** y se calcula con los pesos de lo que realmente se compra (monto por clase de
`compras` / aporte, incluido el sobrante por unidades como liquidez). Si el motor no puede derivarlos, el titular es `s/d`
con motivo, nunca el número de los pesos objetivo. En `rebalanceo_compra_venta` la tarjeta dice «ganancia del aporte, sin
contar lo que se vende» o `s/d`.

## 2. Costos con varios brokers

### 2.1 Catálogo y lista de compras del fixture (EJEMPLO INVENTADO)

`mercado`: derechos `cedear` 0,05 %, `letras` 0,001 %, `bonos` 0,01 % · IVA 21 % · `iva_sobre_derechos` `true`.

| Broker (plan `estandar`) | cedear | letras | bonos | `incluye_derechos` | `incluye_iva` |
|---|---|---|---|---|---|
| `BRK_A` | 0,50 %, sin mínimo | 0,20 %, sin mínimo | 0,50 %, sin mínimo | `false` | `false` |
| `BRK_B` | 0,40 %, mínimo `$ 1.500` | 0,15 %, sin mínimo | 0,40 %, mínimo `$ 1.500` | `true` (los derechos ya están adentro) | `false` |
| `BRK_C` | 0,55 %, sin mínimo | 0,20 %, sin mínimo | 0,55 %, sin mínimo | `null` | `null` |
| `BRK_S` | todo `null` | | | | |

Lista de compras del aporte 1.000.000 (la misma para todos): `SPY` (cedear) 400.000 · `QQQ` (cedear) 100.000 · `LT03`
(letras) 200.000 · `XB01` (bonos) 100.000 · `LIQUIDEZ` 200.000 (no lleva costo, ver OG-6).

### 2.2 Costo por broker, línea por línea

`BRK_A` (comisión + derechos + IVA 21 % sobre ambos):

| Línea | Comisión | Derechos | IVA | Total |
|---|---|---|---|---|
| SPY 400.000 | 2.000,00 | 200,00 | 462,00 | 2.662,00 |
| QQQ 100.000 | 500,00 | 50,00 | 115,50 | 665,50 |
| LT03 200.000 | 400,00 | 2,00 | 84,42 | 486,42 |
| XB01 100.000 | 500,00 | 10,00 | 107,10 | 617,10 |
| **Total** | | | | **4.431,02** → 0,44 % del aporte |

`BRK_B` (derechos incluidos: 0; mínimo `$ 1.500` se aplica por orden):

| Línea | Comisión | Derechos | IVA | Total | Mínimo |
|---|---|---|---|---|---|
| SPY 400.000 | 1.600,00 (0,4 %, el mínimo no actúa) | 0,00 | 336,00 | 1.936,00 | no |
| QQQ 100.000 | 1.500,00 (0,4 % = 400 < 1.500) | 0,00 | 315,00 | 1.815,00 | sí |
| LT03 200.000 | 300,00 | 0,00 | 63,00 | 363,00 | no hay |
| XB01 100.000 | 1.500,00 (0,4 % = 400 < 1.500) | 0,00 | 315,00 | 1.815,00 | sí |
| **Total** | | | | **5.929,00** → 0,59 % del aporte | |

`BRK_C` (flags `null`: se suman derechos e IVA, que es lo conservador, y el costo queda `incierto = true`):

| Línea | Comisión | Derechos | IVA | Total |
|---|---|---|---|---|
| SPY 400.000 | 2.200,00 | 200,00 | 504,00 | 2.904,00 |
| QQQ 100.000 | 550,00 | 50,00 | 126,00 | 726,00 |
| LT03 200.000 | 400,00 | 2,00 | 84,42 | 486,42 |
| XB01 100.000 | 550,00 | 10,00 | 117,60 | 677,60 |
| **Total** | | | | **4.794,02** → 0,48 % del aporte, `incierto` |

`BRK_S`: `s/d`, motivo «BRK_S: falta comisión de cedear en el catálogo». Basta una línea sin tarifa para que **todo** el
broker sea `s/d` (un costo parcial subestima: nunca se compara contra los otros).

### 2.3 Caso C-1 · tres brokers (A, B con tarifa; S sin dato), selección `[BRK_A, BRK_B, BRK_S]`

| Salida | Valor esperado |
|---|---|
| `costosPorBroker` ordenado | A `4.431,02` (0,44 %) · B `5.929,00` (0,59 %) · S `s/d` al final con su motivo |
| `brokerElegido` | `BRK_A` |
| Texto, con `principal = BRK_B` | «Conviene operar en BRK_A: $ 4.431,02 (0,44 % del aporte). Tu broker principal, BRK_B, costaría $ 1.497,98 más (0,15 puntos del aporte).» |
| Texto, con `principal = BRK_A` | «Conviene operar en BRK_A: …» sin comparación (ya es el principal) |
| Texto, con `principal = BRK_S` | «Conviene operar en BRK_A… No pudimos comparar con BRK_S: sin tarifa.» |
| Tabla «Comparar brokers» | 3 filas; S sin costo ni porcentaje, motivo visible |
| El mismo caso con `[BRK_A]` solo | sin tabla; «Costo en BRK_A: $ 4.431,02 (0,44 % del aporte)» |

Que B salga más caro a pesar de tener porcentaje menor (0,40 % contra 0,50 %) es lo que prueba que el motor compara
**pesos de la misma lista** y no porcentajes de tabla: B pierde por los mínimos y por no tener los derechos separados.

Cuenta de la diferencia: 5.929,00 − 4.431,02 = 1.497,98; en puntos del aporte 0,5929 − 0,4431 = 0,1498 → «0,15»; relativa
+33,8 %.

### 2.4 Caso C-2 · IVA y derechos incluidos o no, de forma pareja

El costo comparado es **siempre el costo total** (comisión + derechos + IVA), sin importar cómo lo publique cada broker.

- `BRK_B` incluye derechos: se suma 0 de derechos y por eso queda comparable con `BRK_A`, que los cobra aparte.
- Un arancel con `incluye_iva = true` no recibe IVA adicional; con `false` sí; con `null` sí (conservador) y `incierto = true`.
- Selección `[BRK_A, BRK_C]`: A `4.431,02`; C `4.794,02` incierto. Elegido `BRK_A`. Texto agrega: «BRK_C: IVA y derechos
  sin confirmar; si los incluye, costaría entre $ 3.700,00 y $ 4.794,02». (El mínimo `$ 3.700,00` = solo comisiones: 2.200 +
  550 + 400 + 550. El rango es opcional; el rótulo «sin confirmar» y el tilde en la tabla son obligatorios.)
- Variante `BRK_C′` con 0,40 % cedear, 0,15 % letras y 0,40 % bonos, flags `null`: líneas 2.178,00 + 544,50 + 365,42 +
  496,10 = `3.584,02` incierto, por debajo de `BRK_A` (4.431,02). Gana `BRK_C′` por 847,00 y el texto igual dice «sin
  confirmar»: ganó con el peor supuesto, así que ganaría también con el mejor.
- Prueba de pareja: con `mercado.derechos.cedear.pct = null` (el estado actual de `comisiones.json`), todo broker con
  `incluye_derechos ≠ true` da `s/d` («Faltan derechos de mercado para cedear»). Con ese catálogo `BRK_B` (que los incluye)
  sería el **único** con costo, y «ganaría» por default: es el falso positivo que cierra OG-4 y OG-5.

### 2.5 Caso C-3 · mínimos y cantidad de líneas (el ranking depende de la lista)

El mínimo se aplica por orden (por ticker). Mismo aporte de 400.000 en renta variable, dos listas distintas:

| Lista | `BRK_A` | `BRK_B` | Gana |
|---|---|---|---|
| 1 línea: `SPY` 400.000 | 2.662,00 | 1.936,00 | `BRK_B` |
| 4 líneas: 4 CEDEAR de 100.000 | 4 × 665,50 = 2.662,00 | 4 × 1.815,00 = 7.260,00 | `BRK_A` |

Conclusión que se prueba: el ranking cambia con la lista; por lo tanto **la lista de compras es una sola** para todos los
brokers (la armada sin costos de broker), y los costos se calculan sobre esa lista. Nunca una lista por broker (OG-4).
`minimoActuo` se muestra por línea («mínimo de $ 1.500 aplicado»).

### 2.6 Caso C-4 · tramos por volumen: se usa el de menor volumen

`BRK_T` (EJEMPLO INVENTADO, derechos aparte, IVA aparte, sin mínimo): cedear por volumen mensual: hasta 5.000.000 → 0,60 %;
de 5.000.000 a 10.000.000 → 0,40 %; más de 10.000.000 → 0,25 %. Aporte 12.000.000, una línea `SPY` de 6.000.000.

| Tarifa usada | Cálculo | Total |
|---|---|---|
| **Correcta: tramo de menor volumen, 0,60 %** | 36.000 + 3.000 (derechos 0,05 %) + 8.190 (IVA 21 % × 39.000) | `47.190,00` (0,79 %) |
| Incorrecta: tramo según el aporte, 0,25 % | 15.000 + 3.000 + 3.780 | `21.780,00` |

Contra `BRK_A` (39.930,00 para esa línea: 30.000 + 3.000 + 6.930), con la regla correcta gana `BRK_A`. Reglas:

- «Menor volumen» = el tramo con el `desde` más chico, **sin importar el orden** en que llegaron los tramos del extractor
  (prueba con los tramos invertidos).
- Si los tramos no traen `desde` (no se puede saber cuál es el de menor volumen) → `s/d`, no se adivina.
- Si el tramo de menor volumen tiene un porcentaje menor al siguiente (tramos «crecientes», raro) se usa igual y se
  guarda un aviso de «tramos no decrecientes».
- El texto del globo: «Tarifa del primer tramo de volumen; con más volumen mensual podría ser menor» (OG-8).

### 2.7 Caso C-5 · «Todos» equivale a la lista completa, empate y determinismo

- Catálogo del fixture `[BRK_A, BRK_B, BRK_C, BRK_S]`. Selecciones `[]` (todos), `["BRK_A","BRK_B","BRK_C","BRK_S"]` y
  `["BRK_S","BRK_C","BRK_B","BRK_A"]` dan el **mismo** `costosPorBroker` (mismo orden de salida), el mismo `brokerElegido`
  y la misma `huellaEntrada`. La huella normaliza: ids únicos, ordenados por orden del catálogo, `todos` expandido al
  catálogo vigente.
- Ids desconocidos (`"XYZ"`) se ignoran. Si no queda ninguno, equivale a todos y la pantalla lo avisa.
- **Empate** (EJEMPLO INVENTADO, `BRK_D` con exactamente las tarifas de `BRK_A`): totales iguales al centavo. Regla única
  (Python y TS): 1) menor total; 2) si hay empate, el broker principal del perfil si está entre los empatados; 3) si no, el
  primero en orden del catálogo. Resultado igual para `[A, D]` y `[D, A]`. Hoy `broker_mas_barato` elige el primero **de la
  lista recibida** (ver OG-3). Texto en empate: «BRK_A y BRK_D cuestan lo mismo: $ 4.431,02».
- Un broker `s/d` no entra al desempate: agregarlo o sacarlo de la selección no cambia el elegido (propiedad I-C3).
- Sin operaciones que costear (100 % liquidez, G23 caso 2d): todos dan `0,00`, no hay «Conviene operar en X»; el texto es
  «No hay operaciones para costear con este reparto».

### 2.8 Caso C-6 · un solo broker con dato (G24, antes de que existan tarifarios bajados)

Selección `[BRK_A, BRK_B, BRK_S]` donde **solo** `BRK_B` tiene tarifa (propias de la persona), `BRK_A` y `BRK_S` en `s/d`:

- `brokerElegido = BRK_B` (el único calculable; un `s/d` no gana).
- El texto **no** puede decir «Conviene operar en BRK_B»: no se sabe si `BRK_A` es más barato. Dice «El más barato entre los
  que tienen tarifa: BRK_B ($ 5.929,00). Sin dato: BRK_A, BRK_S.» «Conviene operar en» se reserva para cuando **todos** los
  elegidos tienen dato (OG-4).
- Si ninguno tiene dato: `brokerElegido = null`, «Costo estimado: s/d. Cargá tu comisión en Configuración» y la lista de
  compras se arma sin descontar costos. Nunca `$ 0`.

### 2.9 Caso C-7 · precedencia de la tarifa (B5)

| Hay… | Se usa | Procedencia que se muestra |
|---|---|---|
| propia 0,40 % (desde 2026-03-01), tarifario bajado 0,50 % (19/12/2026), `comisiones.json` `null` | 0,40 % | «cargado por vos el 2026-03-01» (y el globo: «el tarifario público dice 0,50 %») |
| solo tarifario bajado 0,50 % | 0,50 % | «tarifario de BRK_A al 19/12/2026» |
| tarifario bajado **retenido** (cambió más de 50 %, ver §3) | la última tarifa usada (anterior) | «tarifario de BRK_A al <fecha de la usada>», más aviso |
| `comisiones.json` con 0,45 % cargado a mano y tarifario bajado 0,50 % | 0,50 % | el tarifario le gana al JSON |
| nada | `s/d` | «sin tarifa» |
| propia solo de `minimo_ars` = 1.000; tarifario `comision_pct` 0,50 | pct 0,50 y mínimo 1.000, **por campo** | cada campo con su procedencia («cargado por vos» y «tarifario») |

La precedencia es por campo, como hoy en `_arancel_efectivo`. Test de paridad entre `_arancel_efectivo` (Python) y TS.

### 2.10 Caso con valores leídos el 19/12/2026 (H5) para ver el efecto; **no** usarlo como valor esperado hasta cerrar OG-5

Con los porcentajes de la tabla H5 sobre un aporte de 1.000.000 en CEDEAR, derechos 0,05 % + IVA sobre ambos, derechos
asumidos iguales en todos los brokers: IOL 0,5 % → 0,6655 % (`6.655,00`); Bull 0,5 % → 0,6655 % (`6.655,00`, empate con IOL);
PPI 0,6 % → 0,7865 % (`7.865,00`). Letras: IOL 0,20 % → 0,2432 %. Efecto que se ve: IOL y Bull empatan, y por eso el
desempate tiene que ser explícito. Efecto que no se puede afirmar: que derechos de PPI y Bull sean 0,05 % (OG-5), ni que el
«orientativo» de Bull sea firme (OG-11).

## 3. Validación de tarifas (B4) y antigüedad

`TarifaBroker` de ejemplo: IOL, `cedear`, comisión usada actual 0,50 %.

### 3.1 Rango 0 a 3 %

| Valor leído | Resultado |
|---|---|
| 0,50 % (primera lectura, sin anterior) | se guarda y se usa |
| 3,00 % | se guarda y se usa (límite incluido) |
| 3,01 % | rechazada: se guarda el rechazo con motivo («fuera de 0–3 %»), no se usa |
| −0,10 % | rechazada |
| 0 % (primera lectura) | se guarda y se usa; el texto dice «sin comisión de tarifario» (puede ser promoción) |
| 50 % (por ejemplo, `0,5` leído como `50` o `5`) | rechazada por rango |
| `null`, `""`, `"s/d"`, `NaN` | `s/d`; no se interpreta como 0 |
| `"0,5 %"` (coma decimal, símbolo) | se normaliza a 0,5 (el extractor lo prueba con fragmentos reales grabados) |
| mínimo en pesos negativo | rechazado |
| derechos de letras 0,001 % | válido (entre 0 y 3) |

Guarda de escala (recomendada, OG-10): una **comisión** > 0 y < 0,01 % (por ejemplo 0,005 por haber leído la fracción 0,005
en lugar del porcentaje 0,5) se guarda y se retiene como un cambio grande. No aplica a derechos (las letras valen 0,001 %).

### 3.2 Cambio de más de 50 % contra la anterior usada

Base de comparación: la **última tarifa usada** (no la última guardada). Relación = |nueva − usada| / usada; solo se
retiene si **supera** 50 %.

| Anterior usada | Nueva | Cambio | Resultado |
|---|---|---|---|
| 0,50 % | 0,55 % | +10 % | se usa la nueva |
| 0,50 % | 0,75 % | +50 % exacto | se usa (el límite no se supera) |
| 0,50 % | 0,76 % | +52 % | **se guarda y no se usa**; se sigue usando 0,50 % |
| 0,50 % | 0,20 % | −60 % | se guarda y no se usa (bajas grandes también: un broker que «de golpe» es barato ganaría por error) |
| 0,50 % | 0 % | −100 % | se guarda y no se usa |
| 0 % | 0,30 % | de 0 a algo | se retiene (división por cero: se trata como cambio grande) |
| 0 % | 0 % | 0 | sin cambio |
| 0,001 % (derechos) | 0,0015 % | +50 % exacto | se usa |
| 0,001 % | 0,0016 % | +60 % | se retiene |

Comportamiento posterior (todo con `tarifas_broker` append-only):

- **El mismo valor retenido al día siguiente no duplica avisos** y se sigue comparando contra la última usada, no contra la
  retenida. Sigue retenido hasta que la persona lo confirma.
- «Confirmar» agrega una fila de confirmación (no edita la anterior) y desde ahí se usa la nueva.
- El aviso es una frase: «IOL cambió la comisión de CEDEAR de 0,50 % a 0,76 %: no la usamos hasta que la confirmes.»
- Con una tarifa retenida el costo de ese broker sale con la anterior, rotulado «tarifa anterior» y su fecha.
- Un cambio de bandera `incluye_iva` o `incluye_derechos` (de `false` a `true` o al revés) se trata **igual que un cambio
  de más de 50 %**: baja el costo del broker un 21 % por un solo `+ IVA` mal leído (OG-10).

### 3.3 Tarifa vieja y fecha

La fecha que se muestra es la de la **última lectura exitosa** (no la primera vez que se vio ese valor). Fecha en hora de
Buenos Aires, días calendario.

| Estado | Texto de la procedencia |
|---|---|
| Leída hoy | «tarifario de IOL, hoy» |
| Leída hace 3 días (corrida con la fuente caída) | «tarifario de IOL al 16/12/2026» |
| Hace más de 30 días | «tarifario de IOL al 14/11/2026 (hace 35 días: puede haber cambiado)» |
| Hace más de 180 días | no se usa para elegir broker: `s/d` con «tarifa de hace 7 meses, volvé a bajarla» (los 30 y 180 son propuesta; registrar en `decisiones_autonomas.md`) |
| Vigencia publicada «desde el 1/7/2026» | se muestra aparte como «vigente desde el 1/7/2026»; no reemplaza a la fecha de lectura |
| Vigencia en el futuro («desde el 1/1/2027», leída el 19/12/2026) | no se usa todavía; se sigue con la anterior y se avisa |
| Corrida con la fuente caída y hay tarifa guardada | se usa la guardada, con su fecha; la corrida **no** se detiene |
| Corrida con la fuente caída y no hay nada guardado | `s/d`; no se cae a un valor inventado ni a `comisiones.json` con `null` |
| Misma tarifa leída hoy sin cambios | se registra la lectura de hoy (fila nueva); la procedencia dice «hoy», no la fecha del primer registro |

Prueba de reloj: fecha fija inyectada, nunca `Date.now()`.

## 4. Invariantes y anti-casos

### 4.1 Invariantes de la tarjeta de ganancia (propiedades, sobre el fixture y los 3.000 vectores)

| # | Invariante |
|---|---|
| I-G1 | Si hay inflación: `ganancia = aporte × esperado_real` al peso; y `nominal(esperado) = aporte × inflación + ganancia × (1 + inflación)` ± 1 peso |
| I-G2 | `p10 ≤ p90`. Con escenarios reales: `−cvar × aporte ≤ p10 × aporte` (el promedio del peor 5 % no es mejor que el p10). Nunca se afirma `p10 ≤ esperado ≤ p90` |
| I-G3 | El titular no depende de `aporte` más que linealmente: `ganancia(2·aporte) = 2·ganancia(aporte)` ± 1 |
| I-G4 | Tono neutro para cualquier signo. Signo `+`, `−` o sin signo (cero) coherente con el valor redondeado |
| I-G5 | Misma entrada, misma salida byte a byte; paridad Python/TS ± 1 peso |
| I-G6 | `esperado` del titular = `contraInflacion.esperado` de la **misma** clave de plan (3, 6 o 12): `moderado_3` y `moderado_6` dan titulares distintos en el fixture (5.700 y 15.350 con 1.000.000) |
| I-G7 | Con `justificado = false` el título no dice «ganancia» ni «recomendado» |
| I-G8 | Cada cifra de pesos lleva plazo, fuente y fecha de la inflación; si falta, `s/d` |
| I-G9 | La ganancia en pesos y los costos en pesos **no** van a la IA (solo porcentajes). Prueba sobre el payload de `consulta_ia` y `resumen_costos_para_ia` |

### 4.2 Invariantes de costos y brokers

| # | Invariante |
|---|---|
| I-C1 | `total = Σ líneas`, `línea = comisión + derechos + IVA`, todo en centavos, todo ≥ 0, jamás `NaN` |
| I-C2 | `brokerElegido` es el de menor total entre los que tienen dato; nunca uno `s/d`. Si todos son `s/d`, `null` |
| I-C3 | Agregar o sacar de la selección un broker `s/d` no cambia el elegido ni los costos de los demás |
| I-C4 | Subconjuntos: si X gana en S y X ∈ S′ ⊆ S, X gana en S′ |
| I-C5 | La diferencia contra el principal es ≥ 0 y es 0 si el principal es el elegido; si el principal es `s/d` o no está elegido, no hay diferencia (no se inventa) |
| I-C6 | `[]`, la lista completa y cualquier permutación dan lo mismo (resultado y `huellaEntrada`) |
| I-C7 | Todos los brokers se miden sobre la **misma lista de compras** |
| I-C8 | Paridad exacta Python/TS: totales, líneas y el elegido idénticos como cadenas de centavos |
| I-C9 | Un costo con `incierto = true` lo dice en la tabla y en el texto, y nunca se presenta como exacto |
| I-C10 | Todo costo viaja con procedencia (propia, tarifario con fecha, `comisiones.json`). Sin procedencia no se muestra |

### 4.3 Invariantes de validación

I-V1: una fila retenida o rechazada nunca llega a `costo_operacion`. I-V2: `tarifas_broker` solo crece (los triggers
bloquean `UPDATE` y `DELETE`). I-V3: la misma lectura con el mismo hash produce el mismo veredicto. I-V4: ninguna tarifa
sin fecha de lectura se usa.

### 4.4 Anti-casos (lo que NO debe pasar)

1. Ganancia calculada con el nominal, o con el esperado en dólares (`riesgo.esperado`), o con el esperado de otra clave de
   plazo.
2. Mostrar `riesgo.p10/p90` (dólares) junto a un esperado real cuando `enPesosReales = false` (rango descentrado).
3. Usar `pesosPorClase` (objetivo) para la ganancia del aporte en un modo de rebalanceo.
4. Verde o rojo en el esperado; «+» en un cero; `−$ 0`.
5. Decir «ganancia» con esperado negativo; decir «garantizada», «segura» o «sin riesgo»; omitir «por encima de la inflación».
6. Mostrar `$ 0` de ganancia o de costo cuando en realidad falta el dato.
7. Restarle los costos otra vez a la ganancia (el modelo ya los descontó; ver OG-7).
8. Un broker `s/d` que gana, o aparece primero, o aparece con `$ 0,00`.
9. Un broker con tarifa parcial (cedear sí, letras no) que compite con el costo de solo lo que tiene.
10. Comparar porcentajes de tabla en lugar de pesos de la misma lista; una lista de compras distinta por broker.
11. Sumar IVA a uno y no a otro por cómo lo publica cada broker; sumar derechos a uno y no al otro.
12. Elegir el tramo de volumen por el monto del aporte en vez del de menor volumen.
13. Desempate según el orden en que la persona tildó los brokers.
14. Usar una tarifa retenida, rechazada, futura o de más de 180 días.
15. Pisar o borrar una tarifa guardada; usar la tarifa de `comisiones.json` sobre una bajada.
16. Inventar derechos, IVA sobre derechos o una tarifa para que «Costo estimado» deje de decir «Sin dato».
17. Mandar a la IA montos en pesos, el broker elegido o el costo en pesos.
18. Que «Todos» deje de equivaler a la lista completa cuando se agrega un broker al catálogo (con un id explícito viejo no
    equivale; la preferencia guarda la palabra `"todos"`, no la lista expandida).

## 5. Objeciones al diseño

Cada una con su severidad. **[BLOQUEA]** = no se une a `main` con ella abierta (regla del prompt: ninguna objeción abierta
del economista sobre un número).

**OG-1 [BLOQUEA G24]. La ganancia tiene que ser la del aporte, con los pesos de lo que se compra.** El motor mide
`pesosPorClase` (el objetivo). En `rebalanceo_compra` y `rebalanceo_compra_venta` la compra va a lo que falta y la cifra de
la tarjeta sería de otra cosa (caso G1-g: 11.500 contra 3.000). Pedido: pesos de la compra, o `s/d` con motivo. Test G1-g.

**OG-2 [BLOQUEA G24]. El contrato de «Rendimiento real» no alcanza para el rango ni para el nominal.** `ResultadoReal` tiene
`esperado`, `probPerder`, `inflacion` y `supuesto`; faltan `p10`, `p90`, `nominal`, `fuente` y el valor de liquidez
(`por_clase[liquidez]` existe en `RealPlan`). En el mundo estimado los percentiles de `riesgo` están en dólares y hay que
desplazarlos como ya hace `probPerder`; si no, el rango sale descentrado (anti-caso 2). Pedido: agregarlos en Python y TS,
rotular «estimado», regenerar los vectores. Tests G1-d y G1-a.

**OG-3 [BLOQUEA G24]. Desempate y orden de la selección.** `broker_mas_barato` elige el primero de la lista recibida con
menor total (`<` estricto) y la lista viene en el orden en que se armó, así que un empate depende del clic. Contradice
«mismas entradas, mismo resultado» y rompe «Todos equivale a la lista completa». Pedido: la regla de §2.7 en Python y TS y
normalización en la huella. Tests C-5.

**OG-4 [BLOQUEA G24 y G25]. Lista de compras única, `incierto` propagado y el texto «Conviene operar en».**
(a) `comprasConModo` recorta lotes si la liquidez no alcanza para pagar costos, por lo que la lista depende del broker;
los costos por broker se calculan sobre la lista base sin costos de broker (C-3). (b) `evaluarCostosLista` suma totales y
**descarta** `incierto`; hay que propagarlo (I-C9). (c) Con un solo broker con dato, o con un broker `incierto` que podría
ganar, el texto no puede afirmar «Conviene» (C-2, C-6). (d) Con `!broker` la función devuelve total `0` y la pantalla
mostraría `$ 0`: debe ser `null`.

**OG-5 [BLOQUEA G25]. `mercado.derechos.*.pct` está en `null` y sin eso casi todo broker es `s/d`.** En `calculo.py` y
`costos.ts`, si el broker no declara `incluye_derechos = true` y el derecho de mercado es `null`, el costo es `s/d`. Aunque G25 baje
las comisiones de IOL, PPI y Bull, «Costo estimado» seguiría diciendo «Sin dato». La única fuente leída son los derechos
que publica IOL (0,05 % acciones y CEDEARs, 0,01 % bonos, 0,001 % letras); BYMA da 404. Hay que decidir y registrar en
`decisiones_autonomas.md`: usar los de IOL como derechos del mercado, **declarados como supuesto** («derechos de BYMA según
IOL, asumidos iguales para todos los ALyC», con procedencia y fecha), o dejarlos `null` y que no haya ranking. Lo mismo para
`iva_sobre_derechos` (IOL publica «+ IVA» sobre derechos: `true` con esa fuente) y para si PPI/Bull incluyen derechos (se
deja `null` → conservador, `incierto`). No inventar.

**OG-6 [NO BLOQUEA, texto obligatorio]. La liquidez y su comisión de caución no entran en el costo.** `evaluarCostosLista`
salta `LIQUIDEZ`. Pero los brokers cobran distinto la caución (IOL publica 0,15 % mensual; PPI 2 % anual + IVA) y en un
plan de 3 meses la liquidez pesa hasta 45 %. Ilustrativo (valores H5, sin validar): sobre 450.000 en 3 meses, 0,15 % × 3 =
0,45 % → 2.025 en IOL contra 2 % / 4 × 1,21 = 0,605 % → 2.723 en PPI: del orden del costo de los CEDEAR (3.660 sobre
550.000). El ranking podría cambiar. Hasta incorporarla, la tabla dice «no incluye caución» y «Conviene operar en»
no se presenta como el costo total del reparto. Además, `mu` de liquidez es la tasa de caución sin la comisión: dentro de
«Ganancia esperada» la liquidez rinde un poco más de lo real. Anotar en `decisiones_autonomas.md`.

**OG-7 [NO BLOQUEA]. Costos del modelo contra costo del broker mostrado.** `mu` ya descuenta el costo ida y vuelta del
broker **principal** (o 1,2 % por defecto, `costos_grupos_para_planes`). «Costo con <broker>» es solo la compra, y el
broker elegido puede ser otro. No se resta de la ganancia; el globo dice «ya incluye costos estimados del modelo (ida y
vuelta con tu broker principal o 1,2 %), que pueden diferir del costo de <broker>».

**OG-8 [NO BLOQUEA]. «Tramo de menor volumen» sesga contra los brokers con tramos cuando el aporte es grande** (caso C-4:
47.190 contra 21.780). Es la regla pedida y es conservadora para una persona con aporte chico. El texto lo aclara; si el
aporte supera el tope del primer tramo, se agrega «tu volumen mensual podría pasar al siguiente tramo».

**OG-9 [NO BLOQUEA, importante]. La fecha de la tarifa es la de la última lectura exitosa.** Con tabla append-only, si se
guarda una fila solo cuando cambia el valor, una tarifa estable parecería vieja. Pedido: una fila por lectura exitosa, o un
registro de lecturas aparte. Los umbrales de 30 y 180 días son propuesta mía y se registran como decisión.

**OG-10 [NO BLOQUEA, recomendado fuerte]. Guardas extra en B4.** Cambio de bandera de IVA o derechos tratado como cambio
grande; comisión entre 0 y 0,01 % (error de escala) retenida; confirmar es una fila nueva. Sin esto el 50 % no atrapa un
`+ IVA` mal leído (21 %) ni una fracción tomada por porcentaje en la primera lectura (que no tiene anterior).

**OG-11 [NO BLOQUEA]. Brokers dudosos.** Bull publica «orientativos» y «sin IVA ni derechos» (ambiguo): se carga
`incluye_iva = false`, `incluye_derechos = false` con `incierto = true` y procedencia «orientativo». IEB, Balanz y Cocos
siguen `s/d`; ninguno gana mientras tanto. Se registra el motivo de cada `s/d` en pantalla.

**OG-12 [NO BLOQUEA]. Dos cálculos de «el más barato».** `_armar_costos_ia` usa `aporte / 5` como orden de CEDEAR y
`principal` para la IA; la pantalla usará la lista completa. Pueden discrepar. Recomiendo una sola función para ambos y que
a la IA solo viajen porcentajes (ya es así; I-G9 lo prueba).

**OG-13 [NO BLOQUEA]. Edad del paquete.** La ganancia es «en N meses» desde la fecha del paquete, no desde hoy (O11 de
G23). El globo muestra la fecha de la inflación y del paquete.

**OG-14 [NO BLOQUEA]. Propias por campo.** La persona carga una comisión y la bandera de IVA hereda del tarifario. Si su
tarifa ya incluye IVA, el costo queda 21 % alto. La pantalla de carga debería pedir las banderas junto al porcentaje, o
avisar «usamos IVA aparte (del tarifario)».

## 6. Qué hace falta para aprobar G24 y G25

**G24:** C-1, C-5 (incluido el desempate), C-6 y los casos G1-a a G1-g como tests de motor (Python y TS) y de pantalla;
OG-1 a OG-4 resueltas; I-G1 a I-G9 e I-C1 a I-C8 sobre el fixture; vectores regenerados con las cinco claves y los costos
de los tres brokers del fixture.

**G25:** §3 completa como tests de dominio (`dominio/costos/tarifas.py` puro) con reloj inyectado; C-2, C-3, C-4 y C-7;
OG-4 y OG-5 resueltas; el resto anotadas en `decisiones_autonomas.md`. Que «Costo estimado» deje de decir «Sin dato» para
IOL, PPI y Bull solo se afirma si OG-5 quedó cerrada con fuente citada.

Límites de lo que revisé: leí código y documentación; no corrí pruebas ni miré datos de la persona. Los valores de
mercado son inventados salvo la tabla H5, que es lo que leyó el diseño el 19/12/2026 y no está validada por mí.
