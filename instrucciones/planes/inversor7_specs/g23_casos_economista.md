# G23 · Casos de prueba del Economista («Decidir hoy» por plazo)

Alcance: sección C (C1 a C4) de `inversor7_fuentes_brokers_decidir_y_diseno.md` y punto de control G23 de
`prompt_equipo_inversor7.md`. Leí el código (no corrí nada): `aplicacion/contexto_decision.py`, `dominio/planes/*`
(`planificador.py`, `calculo.py`, `armado.py`, `real.py`, `mercado.py`), `config/planes.json`, `config/perfil.json`,
`interfaz/src/motor/index.ts`, `asignacion.ts`, `riesgo.ts`, `DecidirHoy.tsx` y `instrucciones/12_planes_3_y_6_meses.md`.

Todo lo marcado **EJEMPLO INVENTADO** es dato sintético para pruebas: no es dato de mercado ni de la persona. Los
tickers `XB01`, `LT03`, `ACC_AR_1` y parecidos son inventados a propósito para que nadie los confunda con instrumentos
reales. La aritmética de este archivo está hecha a mano y revisada dos veces; si un valor no da en la corrida, primero
sospechá del código y, si no, avisá al Economista antes de cambiar el valor esperado.

## 0. Convenciones

- Orden de clases (el mismo en Python `CLASES` y en TS `CLASES_RIESGO`):
  `[mercado_amplio, tecnologia_ia, energia, refugio, cripto, acciones_ar, bonos_usd, pesos, dolares, liquidez]`.
  Los pesos van en puntos porcentuales (0 a 100). Abreviaturas: MA, TEC, ENE, REF, CRI, AAR, BON, PES, DOL, LIQ.
- La grilla del planificador es de 5 y 10 puntos (`paso_fino` 5): los repartos del fixture son múltiplos de 5.
- Tolerancias: pesos por clase ±0,01 pp; esperado, CVaR, p10, p90 y probabilidades ±1e-9 en el fixture (los números
  tienen como mucho 5 decimales, así que el redondeo a 6 decimales de `R` no molesta).
- Todo rendimiento de este archivo es **real, en pesos, sobre la inflación esperada del plazo** (mundo
  `pesos_reales`, `escenarios_real`). Cuando diga «nominal» lo digo.
- Perfil de ejemplo = `config/perfil.json` (`es_ejemplo: true`): `max_por_instrumento` 20, `max_por_tema` 15,
  `max_deuda_tesoro_ar` 35, `min_liquidez` 5, bandas 10 y 5 pp. Vehículos: SPY 20 y VEA 15 (mercado_amplio), QQQ 10
  (tecnologia_ia), XLE 5 (energia), GLD 5 (refugio).
- Límites efectivos por clase con ese perfil (`pl.limites`): MA ≤ 35, TEC ≤ 15, ENE ≤ 15, REF ≤ 20, BON ≤ 40
  (dos bonos con q = ½), PES ≤ 20 (un solo instrumento), CRI ≤ 5 y AAR ≤ 15 solo en alto (en moderado 0), LIQ ≥ 5,
  bonos + pesos ≤ 35. Moderado: renta variable ≤ 60, Argentina ≤ 40. Alto: renta variable ≤ 90, Argentina ≤ 60.

## 1. Caso 1 · Paquete sintético con cinco claves distintas

### 1.1 Instrumentos disponibles (EJEMPLO INVENTADO)

Bonos (`BonoEntrada`: ticker, duración, ley, spread): `XB01` dur 2,0 ley ny spread 0,030 · `XB02` dur 2,8 ley ar spread
0,036 · `XB03` dur 3,6 ley ar spread 0,060 · `XB04` dur 5,5 ley ar spread 0,100. Todos con volumen > 0.

Letras (`LetraEntrada`, volumen ≥ 1.000.000.000, `real` > 0): `LT03` 85 días TEM 0,0250 · `LT06` 170 días TEM 0,0260 ·
`LT07` 195 días TEM 0,0275. Acciones argentinas: `ACC_AR_1` a `ACC_AR_4`. Cripto: `IBIT` (CEDEAR). Liquidez: `CAUCION`.

Con las reglas actuales del código esto da, y es la razón de que el fixture sirva para cazar el error de vehículos:

| Clave | Bonos que elige el plan (`duracion_maxima_bonos`: 3 meses = 3, 6 meses = 4, largo = 6 del perfil) | Letra que elige el plan |
|---|---|---|
| `largo` (12) | `XB01` + `XB04` | `LT07` (la de mayor TEM entre 20 y 200 días: regla del perfil) |
| `*_6` | `XB01` + `XB03` | `LT06` (vence entre H−30 y H, H ≈ 182 días) |
| `*_3` | `XB01` + `XB02` | `LT03` (vence entre H−30 y H, H ≈ 91 días) |

Si «Decidir hoy» usara para los tres plazos los bonos y la letra del perfil (como hace hoy `construirDetallado`) compraría
`XB04` (duración 5,5) y `LT07` (195 días) también a 3 meses: ver objeción O1.

### 1.2 Mundo del paquete (EJEMPLO INVENTADO)

Inflación esperada: 2,0 % mensual (REM del BCRA, ficticio) → 3 m 6,1208 %, 6 m 12,6162 %, 12 m 26,8242 %.
`paquete.mundo` = `pesos_reales` en las tres claves de plazo (`"3"`, `"6"`, `"12"`).

Rendimiento real esperado por clase (`mu`, fracción sobre la inflación del plazo, ya neto de costos del modelo):

| Plazo | MA | TEC | ENE | REF | CRI | AAR | BON | PES | DOL | LIQ |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 m | 0,0090 | 0,0110 | 0,0060 | 0,0050 | 0,0150 | 0,0130 | 0,0100 | 0,0060 | −0,0010 | 0,0030 |
| 6 m | 0,0190 | 0,0240 | 0,0130 | 0,0100 | 0,0320 | 0,0260 | 0,0220 | 0,0120 | −0,0020 | 0,0060 |
| 12 m | 0,0400 | 0,0500 | 0,0280 | 0,0200 | 0,0650 | 0,0550 | 0,0480 | 0,0220 | −0,0040 | 0,0120 |

Escenarios reales (`escenarios_real[h]`): 4 escenarios con `p = [0,50; 0,30; 0,15; 0,05]` y `z = [+0,3; +0,5; −1; −3]`
(`Σ p·z = 0`, así que la matriz queda centrada en `mu`). `R[s][k] = mu[k] + z[s]·σ[k]`, con:

| Plazo | MA | TEC | ENE | REF | CRI | AAR | BON | PES | DOL | LIQ |
|---|---|---|---|---|---|---|---|---|---|---|
| σ 3 m | 0,05 | 0,08 | 0,07 | 0,03 | 0,18 | 0,12 | 0,04 | 0,004 | 0,03 | 0,002 |
| σ 6 m | 0,075 | 0,12 | 0,105 | 0,045 | 0,27 | 0,18 | 0,06 | 0,006 | 0,045 | 0,003 |
| σ 12 m | 0,10 | 0,16 | 0,14 | 0,06 | 0,36 | 0,24 | 0,08 | 0,008 | 0,06 | 0,004 |

Con 4 escenarios y `nivel` 0,95 la cola es exactamente el escenario peor (p = 0,05): `cvar = −r_peor`. Y con `S = Σ w·σ`:
`esperado = Σ w·mu`, `cvar = 3·S − esperado`, `p10 = esperado − S`, `p90 = esperado + 0,5·S`,
`prob_perdida = 0,20` en los cinco planes (pierden en los escenarios `z = −1` y `z = −3`).

`piso` = `max(0, mu_liquidez)`: 3 m 0,0030 · 6 m 0,0060 · 12 m 0,0120.
`robustez` = `0,25 pp × meses/12`: 3 m 0,000625 · 6 m 0,00125.
`prob_perder_max_pct` de `planes.json` (no se toca): moderado 35 % a 3 m y 30 % a 6 m; alto 45 % y 40 %.
`topes` (CVaR aceptado, EJEMPLO INVENTADO): moderado_3 0,052 · moderado_6 0,126 · alto_3 0,096 · alto_6 0,256 · largo sin tope.

### 1.3 Resultado esperado por clave (lo que tiene que salir de `ctx.planes[clave]`)

| Clave | plazo | `pesos_clase` [MA, TEC, ENE, REF, CRI, AAR, BON, PES, DOL, LIQ] | `justificado` |
|---|---|---|---|
| `largo` | 12 | [35, 10, 5, 5, 0, 0, 30, 5, 0, 10] | true |
| `moderado_3` | 3 | [15, 5, 0, 5, 0, 0, 10, 20, 0, 45] | true |
| `moderado_6` | 6 | [25, 10, 0, 5, 0, 0, 20, 15, 0, 25] | true |
| `alto_3` | 3 | [20, 10, 5, 5, 0, 5, 10, 15, 0, 30] | true |
| `alto_6` | 6 | [30, 15, 10, 5, 5, 10, 10, 5, 0, 10] | true |

Todas suman 100. Los cuatro de plazo corto cumplen los límites (comprobado clase por clase y los grupos
renta variable, Argentina y Tesoro; `moderado_6` toca el límite de 35 de Tesoro y `alto_6` el de 5 de cripto y el de
15 de tema, a propósito). `largo` es la asignación estratégica del perfil con el cálculo de hoy: bonos 30 (15 + 15),
letra `deseado = 15 − 5 = 10` pero `margen = 35 − 30 = 5` ⇒ 5, liquidez como resto = 10.

Métricas esperadas (aporte de ejemplo 1.000.000 de pesos, **EJEMPLO INVENTADO**, en pesos reales de hoy):

| Clave | esperado real | en pesos | p10 | p90 | CVaR (peor 5 %) | prob. perderle a la inflación | piso | tope |
|---|---|---|---|---|---|---|---|---|
| `largo` | 0,0381 | 38.100 | −0,0477 | 0,0810 | 0,2193 | 0,20 | 0,0120 | — |
| `moderado_3` | 0,0057 | 5.700 | −0,0130 | 0,01505 | 0,0504 | 0,20 | 0,0030 | 0,052 |
| `moderado_6` | 0,01535 | 15.350 | −0,0313 | 0,038675 | 0,1246 | 0,20 | 0,0060 | 0,126 |
| `alto_3` | 0,0069 | 6.900 | −0,0273 | 0,0240 | 0,0957 | 0,20 | 0,0030 | 0,096 |
| `alto_6` | 0,0187 | 18.700 | −0,07265 | 0,064375 | 0,25535 | 0,20 | 0,0060 | 0,256 |

Equivalente nominal (solo para el globo de G24, nunca para el titular): `(1 + real)·(1 + inflación) − 1`:
`moderado_3` 6,7257 % · `moderado_6` 14,3448 % · `largo` 31,6562 %. Una prueba tiene que fallar si «Ganancia esperada» de
`moderado_3` muestra 67.257 en vez de 5.700 (mezclar nominal con real).

### 1.4 Frontera mínima por clave (para que `pesos_clase` salga de `elegir` y no se escriba a mano)

Cada clave de plazo corto lleva tres puntos, ordenados por CVaR:
`P0` = 100 % liquidez (`esperado = mu_LIQ`, `cvar = 3·σ_LIQ − mu_LIQ`: 0,0030 a 3 m y 0,0030 a 6 m, `prob` 0,05);
`P1` = el reparto de la tabla 1.3; `P2` = `P1` pasando 5 pp de liquidez a energía (resultados: `moderado_3` esperado
0,00585 y cvar 0,06045; `moderado_6` 0,0157 y 0,13955; `alto_3` 0,00705 y 0,10575; `alto_6` 0,01905 y 0,2703).
`P2` queda por encima del tope en las cuatro claves y se descarta. `P0` entra por tope y por piso pero está a más de
`robustez` de `P1`, así que `elegir` devuelve `P1`.

Pruebas de servidor (Python), por clave de plazo corto: `pesos_clase == calcular(paquete, nombre, h, monto)["clases"]`
expandido a las 10 clases. La fuente de `pesos_clase` es `calcular`, no una segunda copia de `elegir` (ver O4).

### 1.5 Qué compra «Decidir hoy» (aporte 1.000.000, modo `aislado`, sin tenencias, sin ajustes de IA)

Antes de redondear a unidades (los CEDEAR y bonos se compran enteros: la diferencia queda como «efectivo sobrante por
unidades», aparte de la liquidez del plan). Peso en % y monto en pesos.

| Instrumento | `largo` | `moderado_3` | `moderado_6` | `alto_3` | `alto_6` |
|---|---|---|---|---|---|
| SPY (4/7 de MA) | 20 · 200.000 | 8,5714 · 85.714,29 | 14,2857 · 142.857,14 | 11,4286 · 114.285,71 | 17,1429 · 171.428,57 |
| VEA (3/7 de MA) | 15 · 150.000 | 6,4286 · 64.285,71 | 10,7143 · 107.142,86 | 8,5714 · 85.714,29 | 12,8571 · 128.571,43 |
| QQQ | 10 · 100.000 | 5 · 50.000 | 10 · 100.000 | 10 · 100.000 | 15 · 150.000 |
| XLE | 5 · 50.000 | 0 | 0 | 5 · 50.000 | 10 · 100.000 |
| GLD | 5 · 50.000 | 5 · 50.000 | 5 · 50.000 | 5 · 50.000 | 5 · 50.000 |
| IBIT | 0 | 0 | 0 | 0 | 5 · 50.000 |
| ACC_AR_1 a 4 (¼ de AAR cada una) | 0 | 0 | 0 | 1,25 · 12.500 cada una | 2,5 · 25.000 cada una |
| Bono 1 | XB01 15 · 150.000 | XB01 5 · 50.000 | XB01 10 · 100.000 | XB01 5 · 50.000 | XB01 5 · 50.000 |
| Bono 2 | XB04 15 · 150.000 | XB02 5 · 50.000 | XB03 10 · 100.000 | XB02 5 · 50.000 | XB03 5 · 50.000 |
| Letra | LT07 5 · 50.000 | LT03 20 · 200.000 | LT06 15 · 150.000 | LT03 15 · 150.000 | LT06 5 · 50.000 |
| CAUCION | 10 · 100.000 | 45 · 450.000 | 25 · 250.000 | 30 · 300.000 | 10 · 100.000 |

Pruebas:

- Cada columna suma 100 % y 1.000.000 (más el sobrante por unidades, que es parte del aporte y se muestra aparte).
- `compras(moderado_3) ≠ compras(moderado_6)`, `compras(alto_3) ≠ compras(alto_6)` y los cinco son distintos entre sí
  (distancia L1 de `pesosPorClase` ≥ 10 pp entre 3 y 6 meses del mismo riesgo).
- El **reparto por clase** de «Decidir hoy» (`recalcular(ctx, {horizonte: clave, ajustes: []}).pesosPorClase`) es igual,
  clase por clase, a `clases` de la tarjeta de «Planes» de esa clave.
- `pesosPorClase[liquidez]` es exactamente 45 en `moderado_3` y **no** 50 (trampa: reutilizar `deseado = pesos − min_liquidez`
  de `construirDetallado` le saca 5 pp a la letra y se los manda a liquidez; ver O5). Lo mismo: `moderado_3` letra = 20,
  no 15.
- `alto_6` compra IBIT y las cuatro acciones argentinas (5 % y 10 %); `construirDetallado` de hoy no tiene esas clases
  y las dejaría caer en liquidez: `liquidez` saldría 25 y no 10 (ver O1).
- `moderado_3` usa la matriz de la clave `"3"`: `contraInflacion.esperado` = 0,0057 y **no** 0,01535 (la de `"6"`).

### 1.6 Variante: la chance máxima de perder empuja a liquidez, pero no más abajo del piso

Con la frontera de `moderado_3` y `prob_perder_max_pct["3"] = 15` (solo en el test; en `planes.json` es 35): `bajos = {P0}`
(`P0.prob` 0,05; `P1.prob` 0,20) ⇒ `pesos_clase = [0,0,0,0,0,0,0,0,0,100]`, esperado 0,0030 = piso, `justificado = true`,
y el aviso de `calcular` no aparece. Con el valor real (35) el resultado es `P1`. Esto prueba que `pesos_clase` sale de
`calcular` (que pasa `p_max`) y no de la línea de `_planes_del_plazo`, que llama a `elegir` sin `p_max` (O4).

## 2. Caso 2 · El piso de rendimiento no se cumple

Mismo fixture, clave `moderado_3`, pero con rendimiento real esperado a 3 meses (EJEMPLO INVENTADO, todos negativos):
MA −0,0040, TEC −0,0025, ENE −0,0090, REF −0,0015, BON −0,0060, PES −0,0010, LIQ −0,0030. σ sin cambios.

Razonamiento económico: la liquidez en pesos rinde menos que la inflación esperada del plazo (la caución no la alcanza),
así que `piso = max(0, −0,0030) = 0`. Como **toda** clase espera menos que cero, todo reparto de pesos positivos espera
menos que cero: ninguno llega al piso. Hacer plata «sobre la inflación» no es posible en este mundo sin inventar un
rendimiento. El sistema tiene que decirlo y no empujar a nadie a comprar riesgo para «hacer algo».

Esperado:

- `justificado = false`.
- `motivo` = «Ningún reparto dentro del riesgo aceptado espera ganarle a la inflación ni rendir más que lo más seguro: hoy
  no hay una inversión que lo justifique.» (es el texto que ya usa `calcular` cuando falla solo el piso).
- Reparto de refugio, definido así (determinista): entre `liquidez` y `pesos` se toma la de mayor esperado real; si
  `pesos` gana, se llena hasta `min(max_clase.pesos, límite de Tesoro)` = min(20, 35) = 20 y el resto va a liquidez.
  Acá PES −0,0010 > LIQ −0,0030:
  `pesos_clase = [0,0,0,0,0,0,0,20,0,80]`.
- Qué compra con 1.000.000: `LT03` 200.000 y `CAUCION` 800.000. Cero renta variable, cero bonos en dólares, cero dólares.
- Métricas: esperado −0,0026 (−2.600 pesos reales), `S = 0,0024`, CVaR 0,0098 (−9.800 en el peor 5 %), p10 −0,0050,
  p90 −0,0014, **prob. de perderle a la inflación = 1,00**. La pantalla muestra el esperado con signo y en neutro, no usa la
  palabra «ganancia» y dice «lo menos malo» (no «recomendado»).

Variantes (cada una es un test):

| Variante | Cambio | Resultado |
|---|---|---|
| 2b | `pesos` sin letra para el plazo (`faltan.pesos`) | `pesos_clase` = 100 % liquidez, `justificado=false`, esperado −0,0030 |
| 2c | PES = −0,0050 (peor que liquidez) | 100 % liquidez; no se compra letra «porque sí» |
| 2d | LIQ = +0,0030 y el resto negativo | `P0`: 100 % liquidez, `justificado = true` (esperado 0,0030 ≥ piso 0,0030) y el texto dice «hoy lo mejor es quedarte en liquidez», no «ganancia» |
| 2e | sin tasa de caución (`liquidez` no está en `dentro`) | `pesos_clase = null`, `justificado=false`, «Sin tasa de caución ni BADLAR: no hay con qué armar el plan»; no se propone nada, no se inventa una caución |
| 2f | paquete `estado ≠ ok` (`ctx.planes = {}`) | claves de 3 y 6 meses: `justificado=false`, motivo «No hay planes generados para este plazo: generalos desde Planes», 100 % liquidez, **no** se cae a la asignación estratégica (eso es lo que hoy hace de forma invisible y es la falla H7) |

## 3. Caso 3 · «Largo» sigue la asignación estratégica y coincide con «Planes» a 12 meses

Con el fixture: Planes (`calcular(paquete, "largo", 12, monto)["clases"]` = `paquete["largo"]`) y «Decidir hoy» en `largo`
dan los dos `[35, 10, 5, 5, 0, 0, 30, 5, 0, 10]`.

Cómo comprobar que coinciden (tres niveles, los tres automáticos):

1. **Servidor.** `pesos_por_clase(construir(perfil, bonos, letras, tendencias, ajustes=None)[0])` igual a
   `paquete["largo"]` igual a `ctx.planes["largo"].pesos_clase`. Ojo con el origen: `generar_ahora` toma `largo_filas`
   de `corrida.recomendacion.filas`, que sale de `armar(ajustes)` de la corrida mensual (con `tendencias`).
   Sin corrida usa `construir(perfil, …)` sin tendencias.
2. **Cliente.** `agregarPesosPorClase(construirDetallado(ctx.perfil, ctx.bonos_disponibles, ctx.letras_disponibles,
   {tendencias: ctx.tendencias, ajustes: []}).filas)` igual a `ctx.planes.largo.pesos_clase` en las 10 clases.
3. **Pantalla.** `recalcular(ctx, {horizonte: "largo", ajustes: []}).pesosPorClase` igual a la tarjeta de Planes.

Si hoy no coincide (pasa en estos escenarios, ninguno es ruido numérico):

| Causa | Ejemplo con el fixture | Qué hacer |
|---|---|---|
| `ctx.tendencias` con VEA = false y `paquete["largo"]` armado sin tendencias | Decidir [27,5; 10; 5; 5; 0; 0; 30; 5; 0; 17,5] vs Planes [35; 10; 5; 5; 0; 0; 30; 5; 0; 10] | Alinear la fuente: el paquete tiene que armarse con las mismas tendencias aprobadas que usa la corrida y Decidir hoy; no relajar la tolerancia |
| `recomendacion.filas` con ajustes de IA aplicados en la corrida | Planes ya incluye un ajuste que Decidir hoy parte de cero | `largo_filas` del paquete se arma sin ajustes de IA (el paquete mide la estrategia, no la táctica) |
| Perfil editado después de generar el paquete | `huella` del contexto cambió | Aviso «Los planes se generaron con otra versión de tu perfil: regeneralos»; no mostrar «mismo que Planes» |
| Bonos o letras disponibles distintos (`dia.bonos` vs `corrida.bonos`) | otro bono con el mismo cupo | Usar un solo conjunto: el del paquete (ver O1 sobre `dentro_de_clase`) |

Precedencia cuando difieren y no se puede alinear al instante: manda el paquete de Planes para el reparto por clase (es el
que se midió, tiene piso y escenarios), y la diferencia se muestra. Decidir hoy no compra «otra cosa» en silencio.
Con tendencias (VEA = false) y paquete alineado el esperado en 12 meses es `[27,5; 10; 5; 5; 0; 0; 30; 5; 0; 17,5]` y se
recalcula riesgo con ese reparto (el motor ya lo hace al evaluar `weights`).

Particularidades de `largo` que hoy rompen el invariante económico (O3): en `calcular` no hay `piso` ni `tope`
para `plan == "largo"` (`topes.largo["12"]` = todo `None`, `infracciones = []`). Si la asignación estratégica espera menos
que `max(0, mu_LIQ)` a 12 meses, nada lo avisa. Caso de prueba: mismo `largo` pero con renta variable en 0, BON −0,02,
PES −0,01 y LIQ +0,012 ⇒ esperado = 0,30·(−0,02) + 0,05·(−0,01) + 0,10·0,012 = −0,0053 < piso 0,012 ⇒ `justificado = false` con motivo «Tu asignación de largo plazo espera
ganarle menos a la inflación que quedarte en liquidez». **No** se reemplaza el reparto (es la política de la persona, no
una táctica del sistema): se muestra, se rotula «no justificado hoy» y se deja que la persona decida. Esto se registra en
`decisiones_autonomas.md`.

El selector de riesgo (moderado o alto) no aplica a `largo`: el test de pantalla comprueba que, con `largo`, cambiar el
riesgo no cambia nada y la interfaz lo dice («sigue tu asignación estratégica»).

## 4. Invariantes (tests de propiedades)

Se corren sobre el fixture del caso 1 y sobre los 3.000 vectores regenerados, para las cinco claves, con `ajustes = []`
salvo que se diga otra cosa.

| # | Invariante | Cómo se prueba |
|---|---|---|
| I1 | `Σ pesos_clase = 100 ± 0,01` y `Σ filas.peso = 100 ± 0,01` | todas las claves, también el reparto de refugio de `justificado=false` |
| I2 | Ninguna clase ni fila es negativa, ni `NaN`, ni `Infinity` | idem; los ajustes de IA no pueden dejar una clase < 0 (`Math.max(0, …)` ya existe) |
| I3 | Límites: `cumple(pesos_clase, limites) = []` en las claves de plazo; `largo` contra los límites del perfil (Tesoro ≤ 35, por instrumento ≤ 20, por tema ≤ 15, liquidez ≥ 5) | el plan nunca viola lo que el perfil prohíbe |
| I4 | Si `justificado = true` en una clave de plazo: `esperado_real ≥ max(0, mu_LIQ) − 1e-9` (y por lo tanto ≥ 0) | «ningún plan recomendado espera perderle a la inflación». Si `justificado = false` el invariante no se afirma y la pantalla lo dice |
| I5 | Si `justificado = true`: `cvar_real ≤ tope + 1e-9` | el reparto no pasa el riesgo aceptado |
| I6 | Si `justificado = false`: renta variable = 0, bonos en dólares = 0, dólares = 0; solo `pesos` y `liquidez`; `motivo` no vacío | caso 2 |
| I7 | Determinismo: misma entrada, mismo resultado, byte a byte (`huellaEntrada` y `JSON` del resultado). Paridad Python y TS dentro de 1e-9, incluidas las cinco claves y el reparto de refugio | sin `Date.now`, sin `Math.random`, sin orden de objetos que dependa de inserción |
| I8 | Mismo reparto: `recalcular(ctx, clave).pesosPorClase` = clases de la tarjeta de Planes de esa clave (±0,01 pp, las 10 clases); `contraInflacion.esperado` = `real.esperado` del plan (tolerancia 1e-6 con datos reales por el redondeo a 6 decimales de `R`); `contraInflacion.enPesosReales` = `real.en_pesos_reales` | cada clave |
| I9 | Dependencia del plazo: la matriz de escenarios que usa cada clave es la de su plazo (`"3"`, `"6"`, `"12"`). `moderado_3` y `moderado_6` dan `esperado` distinto en el fixture | corrige la falla `_PLAN_A_CLAVE` hoy en `"6"` |
| I10 | Los tres plazos de un mismo riesgo difieren en el fixture (L1 ≥ 10 pp entre 3 y 6 meses). Con datos reales **no** se afirma, porque pueden coincidir con razón | solo fixture |
| I11 | Con ajustes de IA aplicados: siguen valiendo I1 a I3, cada ajuste dentro de su banda, y se **recontrola** I4 e I5 sobre el reparto ajustado. Un ajuste que lo viola queda «contradice el piso» o «supera el riesgo aceptado» y no se aplica por defecto | hoy `recalcular` solo llama a `cumple` (límites): no mira el tope CVaR ni el piso, y la IA puede subir renta variable +10 pp en una clase |
| I12 | Sin renta variable no propuesta en `justificado = false`: el motor no la «rescata» con una propuesta de IA aplicada por defecto | idem |
| I13 | La suma de lo comprado más el sobrante por unidades es el aporte; el sobrante por unidades **no** se mezcla con la liquidez del plan | `pesosPorClase.liquidez` coincide con `pesos_clase.liquidez` ±0,01 pp; si no, hay una clase perdida en silencio |
| I14 | Procedencia: cada cifra del bloque (esperado, CVaR, piso, tope) viaja con plazo, fuente de inflación (REM del BCRA), mundo (`pesos_reales` o `dolares`) y fecha del paquete | si falta, «s/d», nunca un valor inventado |

## 5. Anti-casos (lo que NO debe pasar)

1. **Mismo reparto para 3 y 6 meses** (la falla actual): `compras(moderado_3) == compras(moderado_6)`. Falla I10.
2. **Usar la matriz de 6 meses para el plan de 3** (la falla de `_PLAN_A_CLAVE`): el esperado y el CVaR de `moderado_3`
   salen de la clave `"6"`. Falla I9.
3. **Mezclar real con nominal o con dólares**: «Ganancia esperada» calculada con el nominal en pesos (67.257 en vez de 5.700), o
   el CVaR en dólares comparado contra un tope en pesos reales. El titular siempre es real; el nominal va en el globo con
   la inflación y su fuente.
4. **Clase perdida en silencio hacia liquidez**: cripto, acciones argentinas o dólares sin vehículo, o un bono sin
   duración válida que «queda en liquidez». Falla I13.
5. **Letra del perfil en un plan de 3 meses** (`LT07`, 195 días) o **bono de duración 5,5 en un plan de 3 meses**
   (`XB04`): el rendimiento que se muestra es el del plan (letra inmunizada a la fecha, bono de duración ≤ 3), el
   instrumento que se compra es otro. Falla la tabla 1.5.
6. **Filtro de tendencia aplicado encima del plan de plazo corto**: el plan ya trae la inclinación por tendencia dentro de
   `mu` (`inclinaciones`); aplicar además «reducido a la mitad bajo su promedio de 200 días» la cuenta dos veces y
   mueve renta variable a liquidez. Para las claves de plazo, `tendencias = null`.
7. **`deseado = pesos − min_liquidez`** reutilizado: el plan ya separa la liquidez mínima; restarla de nuevo le saca
   5 pp a la letra. Falla la prueba de 20 y no de 15.
8. **`justificado = false` y comprar renta variable igual**, o llamar «recomendado» o «ganancia» a un refugio con
   rendimiento real negativo.
9. **Mostrar verde para un esperado** (G24): el esperado no es verde ni rojo, lleva signo.
10. **Un 100 % sin motivo**: `pesos_clase` con ceros y suma 0 cuando no hay datos. O suma 100 o es `null` con motivo.
11. **Ajuste de IA que baja liquidez de 5**, o que pasa el tope CVaR sin avisar (I11).
12. **Caer a la asignación estratégica en las claves de plazo cuando falta el paquete**, o cuando `ctx.planes[clave]` no
    existe. Es exactamente el comportamiento que genera H7 sin que nadie lo vea.
13. **Aprobación que recalcula con otra clave**: `POST /decidir/aprobaciones` con `moderado_3` y el servidor recalcula con
    `"6"`. El test de aprobación compara las filas guardadas con las de la pantalla (huella de entrada incluye la clave).
14. **Orden de ventas para cambiar de plazo**: elegir 3 meses cuando ya se compró un plan de 6 y ordenar vender renta
    variable para llegar al objetivo corto (ver O10).

## 6. Objeciones al diseño C

Cada una con su severidad. **[BLOQUEA]** significa que G23 no puede unirse a `main` con ella abierta (no se une con una
objeción abierta del economista sobre un número, según el prompt de equipo).

**O1 [BLOQUEA]. «Mismo reparto» vale a nivel de clase, no de instrumento, y el diseño solo menciona los vehículos del
perfil.** C2 dice «reparte dentro de cada clase con los vehículos del perfil». Pero el paquete arma los instrumentos por
plazo: `dia.instrumentos(h)` elige bonos con duración máxima 3 (3 meses) o 4 (6 meses), no los 6 años del perfil, y una
letra inmunizada que vence entre H−30 y H (o un bono CER hasta 30 días después). Además el plan puede traer
`cripto` (IBIT), `acciones_ar` (las 4 más operadas) y `dolares` (MEP), clases para las cuales el perfil de «Decidir hoy»
no tiene vehículos y `construirDetallado` no tiene reglas. Resultado si se hace como está escrito: a 3 meses se compra una
letra de 195 días o un bono de duración 5,5 con el rendimiento medido para otra cosa, y las clases sin vehículo caen en
liquidez sin avisar. Pedido: `ctx.planes[clave]` incluye `dentro_de_clase` (`{clase: {ticker: q}}`, ya existe en
`paquete.dentro_de_clase[nombre][h]`) y el motor distribuye con eso, no con el perfil. Test: tabla 1.5, columnas 3 y 6 meses
y `alto_6`.

**O2 [BLOQUEA]. «Igual que Planes» es ambiguo cuando el piso no se cumple.** Planes devuelve `sin_plan` y **no compra
nada** (`posiciones=[]`, `sin_asignar=monto`). C dice que «Decidir hoy» propone liquidez y pesos «igual que Planes», que no
es lo mismo. Hay que definir el reparto de refugio con números (caso 2: mejor de `{liquidez, pesos}` por esperado real,
`pesos` hasta `min(max_clase, Tesoro)`), llamarlo refugio y no recomendación, y mostrar su esperado real aunque sea
negativo. Si no, cada implementador inventa una cifra.

**O3 [BLOQUEA]. En `largo` el invariante «ningún plan recomendado espera perderle a la inflación» no se cumple por
construcción.** `calcular` y `armado.py` no calculan `piso` ni `tope` para `largo`. El reparto estratégico del perfil
puede esperar menos que quedarse en caución y hoy no hay aviso. Pedido: `paquete.topes.largo["12"].piso` (mismo
`piso_de_rendimiento` con `mu` de 12 meses), `justificado` para `largo`, y el criterio del caso 3: se muestra rotulado,
no se reemplaza. Registrar la decisión.

**O4 [BLOQUEA]. `pesos_clase` tiene que salir de `calcular`, no de `elegir` a medias.** `_planes_del_plazo` llama
`elegir(curva, tope, robustez, piso=piso)` sin `p_max` ni `probs`; `calcular` (lo que muestra Planes) llama
`elegir(curva, tope, robustez, prob_max, probs, piso)`. Si C1 toma el primero, el reparto de «Decidir hoy» puede diferir
del de Planes para el mismo plan. Además Planes permite ajustar `tope` y reparto a mano (`guardar_ajuste`); «Decidir hoy»
usa el tope por defecto, lo cual hay que decir en pantalla («reparto con el riesgo estándar del plan»). Pedido: generar
`pesos_clase` llamando a `calcular(paquete, nombre, h, monto)["clases"]` y test del 1.4/1.6.

**O5 [BLOQUEA]. `construirDetallado` mezcla reglas que no corresponden a un objetivo de plan.** (a) Reducción a la mitad
por tendencia (ya incluida en `mu`), (b) `deseado = objPesos − min_liquidez`, (c) liquidez como residual `100 − suma`,
(d) topes por instrumento que mandan el exceso a liquidez. Para las claves de plazo el motor tiene que tomar
`pesos_clase` como objetivo literal, repartir adentro de cada clase por `q` y **verificar** que lo repartido iguale
`pesos_clase` (I13). Si un tope por instrumento recorta algo, se muestra el recorte y la diferencia, no se esconde en
liquidez.

**O6 [NO BLOQUEA, pero va en G23 o en el siguiente punto]. `recalcular` no mira el tope CVaR ni el piso.** Solo llama
`cumple(weights, limites)` (límites de suma y por clase). Las propuestas de IA pueden subir renta variable dentro de la
banda de ±10 pp y el riesgo en el peor 5 % pasa el tope sin que la pantalla lo marque. Pedido I11.

**O7 [NO BLOQUEA]. Cuando el paquete no tiene inflación histórica (mundo en dólares) «no perderle a la inflación» no es lo que se
mide.** `piso` en dólares es `max(0, mu_liq_usd)`; la caución en dólares suele ser negativa y el piso queda en 0 dólares, que no
es 0 real en pesos. En ese caso `contraInflacion.enPesosReales = false` y el motor ya avisa que es una estimación. Pedido:
`ctx.planes[clave].mundo` y que el texto «por encima de la inflación» diga «estimado, sin inflación histórica» en
ese mundo; I4 no se afirma ahí.

**O8 [NO BLOQUEA, importante para el texto]. 3 meses contra 6 meses con letras y CER.**
(1) La letra inmunizada fija el resultado **en pesos**, no en términos reales: el rendimiento real depende de que la
inflación efectiva no supere la esperada (REM). Si sube, el «ganarle a la inflación» se achica. Se mide con los escenarios
reales, pero el texto no puede decir «garantizado». (2) El bono CER del plan puede vencer hasta 30 días **después** del
plazo: se vende con duración sobrante, o sea con riesgo de precio; a 3 meses ese margen pesa más que a 6. (3) Si la
letra vence antes del plazo, el plan supone que se pasa a caución hasta H: «Decidir hoy» tiene que mostrar el
vencimiento y la instrucción («al vencer, pasalo a caución»), que ya está en `paquete.calendario[h]`. (4) Un reparto
a 3 meses con 45 % en liquidez no es «casi todo cash» por timidez: con costo ida y vuelta de 0,6 % × 2 y prima de acciones de
4,62 % anual el premio por riesgo en 3 meses (≈ 1,15 %) no cubre el costo ni el CVaR. La pantalla debería explicarlo en
una frase, para que la persona no piense que el sistema «no se animó».

**O9 [NO BLOQUEA]. Costos: doble conteo y sesgo a favor de liquidez en plazos cortos.** Los rendimientos de las clases ya
descuentan costo ida y vuelta (`costos_ida_y_vuelta_pct`, y si es `null`, el costo por operación del perfil dos veces).
En G24 y G25 se muestra además «Costo con <broker>»: no se resta de «Ganancia esperada» de nuevo; la tarjeta dice «ya
incluye costos estimados del modelo» o se separa. Y el costo se cobra aunque la persona nunca venda; es conservador para
3 meses y debe quedar escrito como supuesto.

**O10 [NO BLOQUEA, recomendado].** En `rebalanceo_compra_venta`, cambiar de 6 a 3 meses puede ordenar **vender** renta variable
hasta llegar al objetivo corto, con un costo ida y vuelta estimado de 1,2 % y sin impuestos (el sistema no calcula
impuestos). Los planes de plazo son tácticos y se aplican al **aporte**. Decisión conservadora: para las claves de plazo
corto el modo por defecto es `aislado` o `rebalanceo_compra`; `compra_venta` exige una confirmación visible con el
costo.

**O11 [NO BLOQUEA]. Antigüedad del paquete.** Los 3 y 6 meses se cuentan desde la fecha del paquete (`paquete.fecha`), no desde
hoy. Si la persona decide 20 días después de la corrida, los «3 meses» ya son 2,3. Mostrar la fecha del paquete y avisar
pasado un umbral (propongo 7 días).

**O12 [NO BLOQUEA]. Lo que garantiza el piso y lo que no.** El piso es sobre el **esperado**, no sobre la probabilidad: el
plan del fixture tiene 20 % de chance de quedar por debajo de la inflación. El texto dice «espera ganarle a la
inflación», nunca «le gana» ni «sin riesgo de perder».

**O13 [NO BLOQUEA, para G24]. «Por encima de la inflación» incluye lo que ya rinde quedarse en caución.** `moderado_3`
del fixture espera +0,57 % real y la liquidez sola +0,30 %: el aporte extra por animarse al plan es +0,27 % (2.700 de
1.000.000, no 5.700). En el globo de «Ganancia esperada» conviene mostrar las dos cifras: sobre la inflación y sobre
quedarse en liquidez. Es el dato que más ayuda a decidir y el que menos se ve.

## 7. Qué hace falta para dar G23 por aprobado

1. Fixture 1.1 a 1.5 como test de integración (servidor y cliente) con las cifras de este archivo.
2. Casos 2 y 2b a 2f.
3. Caso 3 con la divergencia forzada y la resolución elegida registrada.
4. I1 a I14 como pruebas de propiedades (al menos I1 a I9 y I13 automáticas sobre los vectores).
5. O1 a O5 resueltas (o anotadas con motivo y aceptadas por el Economista). O6 a O13 resueltas o anotadas en
   `decisiones_autonomas.md`.
6. Los 3.000 vectores regenerados incluyen las cinco claves y el reparto de refugio; si cambia el golden, revisión de
   `diferencias_golden.md` antes de actualizarlo.

Límites de lo que revisé: leí el código y la documentación; no corrí pruebas ni miré datos de la persona; los valores de
mercado del fixture son inventados y no sirven como estimación de nada real.
