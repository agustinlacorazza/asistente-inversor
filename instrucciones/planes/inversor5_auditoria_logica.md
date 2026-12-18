# Inversor 5 · Auditoría de la lógica: dónde el modelo se contradice

> **Fecha:** 18/12/2026 · **Estado:** diagnóstico; no se cambió código.
> **Base de los números:** código de `main` (d6025d1) recalculado sobre una **copia** de la base de desarrollo
> (corrida #2, 17/12/2026, perfil de **ejemplo**, monto 2.500.000 ARS). Historia en pesos reales 01/2014–11/2026 desde
> la misma copia. No se tocó `software/datos/` ni `%APPDATA%\Inversor\`; sin IA ni brokers.
> **Complementa** `inversor5_documento_estructural.md` (H1–H27) y `inversor5_rendimiento_definicion.md`. Los hallazgos
> de acá se numeran **A1–A10** para no pisar los anteriores. Es una descripción de cómo calcula el programa, no
> asesoramiento financiero.

---

## 0. Conclusión en una página

El sistema **optimiza en un mundo (dólares) y evalúa en otro (pesos reales)**, y los dos mundos no usan el mismo
supuesto del dólar. De ahí salen casi todas las rarezas:

- Para **elegir** el reparto, el dólar sube más que la inflación (y el dólar "quieto" no tiene riesgo).
- Para **mostrar** el resultado contra la inflación, el dólar sube **igual o menos** que la inflación
  (`min(dólar, inflación)`), pero el riesgo se saca de los escenarios en dólares, solo desplazados.

Consecuencia: el riesgo de los pesos y el del dólar quieto quedan **invertidos** respecto de la historia, el
optimizador se refugia en "dólares quietos" y el "23 % de chance de perderle a la inflación" del largo plazo está
subestimado más o menos a la mitad.

La explicación que circula del sistema (*"corre los escenarios históricos hasta que su promedio coincida con la
estimación"*) es cierta, pero omite que esos escenarios están hechos en dólares con dos clases (dólares quietos y
pesos) tratadas de forma que no representa su riesgo real.

---

## 1. Cómo se calcula hoy (verificado en el código)

| Paso | Dónde | Qué hace |
|---|---|---|
| Esperado por clase, **en US$** | `planes/escenarios_plan.py::esperado_instrumento` | Acciones: `rf + β·prima·h/12 − costo`. Bonos: TIR reinvertida − pérdida − costo. Pesos/caución: tasa en pesos convertida con los escenarios del dólar. Dólares quietos: `−costo`. |
| Escenarios | `escenarios_plan.py::matriz`, `riesgo/escenarios.py::matriz` | Ventanas históricas de `h` meses (desde 09/2014 a 3 y 6 m; 01/2013 a 12 m) + 4 episodios de estrés + 1 de impago (4 % de probabilidad repartido en partes iguales). Cada clase se **recentra** para que su media sea el esperado. |
| Optimizador | `planes/planificador.py` | Grilla: máximo esperado con CVaR 95 % ≤ el de la referencia (50 % SPY + 50 % letra de EE. UU., o 100 % SPY). Entre los que rinden hasta 0,25 pp menos que el máximo, el de menor riesgo. |
| Contra la inflación | `planes/real.py`, `motor/riesgo.ts` | Esperado en pesos reales con `dólar = min(suba esperada, inflación)`. Prob. de perder: `r − esperado_usd + esperado_real < 0` sobre los **mismos escenarios en US$**. |

---

## 2. Anomalías graves

### A1 · "Dólares quietos" no tiene riesgo en los escenarios y sí lo tiene en la realidad

En cada escenario, histórico o de estrés, la columna `dolares` vale `0.0` (`escenarios_plan.py:81` y `:119`; en la
caída por impago, `:130`). Medido en pesos reales, el dólar quieto es un activo volátil:

| Dólar quieto, en pesos reales | Modelo | Historia 2014–2026 |
|---|---|---|
| Desvío a 3 / 6 / 12 meses | 0 % | 14 % / 19 % / 27 % |
| Chance de perderle a la inflación | 100 % a 3 y 6 m (pierde solo el costo) | 54 % / 58 % / 64 % |
| Media real | −1,2 % | +0,2 % / +0,3 % / +0,5 % |

El optimizador lo usa como activo "seguro" para cumplir el tope de CVaR: el moderado a 3 meses pone **55 %** ahí
(−0,51 % de esperado), el moderado a 6 meses **50 %**.

### A2 · Los pesos cargan un riesgo cambiario de otra época

`_ventana` (`escenarios_plan.py:91`) arma la columna de pesos como `(1 + tasa de hoy) / (1 + suba del CCL de la
ventana) − 1`: la tasa **actual** (5,25 % a 3 meses) contra devaluaciones de **2014–2023**, cuando la inflación era
otra. Resultado en el modelo:

| Caución a 3 meses | Modelo | Historia (BADLAR real) |
|---|---|---|
| Desvío | 13,3 % | 3,8 % |
| p10 | −20,6 % | — |
| Chance de perderle a la inflación | 44 % | 58 % |

Más riesgo que el S&P 500 (7,7 %) para un instrumento que, contra la inflación, casi no oscila. Y el *nivel* queda
mejor de lo que fue (la BADLAR real promedió −1,1 % a 3 meses, −4,5 % a 12 meses).

### A3 · La chance de perderle a la inflación sale de escenarios en dólares, corridos

`real.py:46` y `riesgo.ts:338` calculan `r − esperado_usd + esperado_real < 0`. La forma de la distribución es la de
dólares; solo cambia el centro. Por A1 y A2, el riesgo por activo queda mal:

| Clase sola | Modelo | Historia |
|---|---|---|
| S&P 500 al CCL, 12 m | 28 % | 36 % |
| Bonos AL30/GD30, 12 m | **9,6 %** | ~27 % (doc. estructural §2.2: ganan 73 % de las ventanas) |
| Reparto de largo plazo, 12 m | **23 %** | ~40 % (doc. estructural §2.1: gana 60 %) |
| Caución, 3 m | 44 % | 58 % |

### A4 · Hay dos supuestos del dólar, y se contradicen

| Diferencia entre la suba esperada del CCL y la inflación | 3 m | 6 m | 12 m |
|---|---|---|---|
| **Modelo en US$** (lo que optimiza) | +1,8 pp | +3,4 pp | **+7,1 pp** |
| **Modelo contra la inflación** (lo que muestra) | ≤ 0 | ≤ 0 | ≤ 0 |
| **Historia 2014–2026** (promedio) | −0,15 pp | −1,1 pp | **−5,0 pp** |
| Ventanas en que el dólar le ganó a la inflación | 46 % | 42 % | 36 % |

Causas dentro del código:
- Los tres escenarios (`acompaña`, `techo`, `salto`) son todos ≥ la inflación. No hay escenario en que el dólar suba
  menos (el peso se apreció en 2021–2026).
- El techo de la banda es del dólar **oficial** y se compara con el **CCL** (`mercado.py::escenarios_dolar`; es
  H17b, sin arreglar).
- A 12 meses `salto = max(techo, 30 %)` coincide con el techo (+41,2 % los dos): hay 40 % de chance de que el dólar
  suba 41 %.

### A5 · El plan elegido es peor que una alternativa trivial en la métrica que se muestra

Con los números del propio sistema, contra la inflación a 3 meses: dólares quietos **−1,20 %**; caución **−0,16 %**.
Aun así el plan moderado a 3 meses pone 55 % en dólares y 5 % en caución, y espera **−0,4 %** real (probabilidad de
perderle: 52,7 %). Está optimizado en un mundo y evaluado en otro.

### A6 · "Conservador" no lo es

`real_por_clase` toma `dólar = min(suba, inflación argentina)`, que equivale a decir que el tipo de cambio real queda
constante **respecto de la inflación argentina únicamente**. Con tipo de cambio real constante, el dólar sube la
inflación argentina **menos la de EE. UU.** (V5-5: no hay CPI de EE. UU. cargado). Efecto: todo activo en dólares
muestra su rendimiento nominal como si fuera real: el S&P 500 a 12 meses da 7,43 % en US$ y 7,43 % "sobre la
inflación". Es optimista, no conservador (más aún frente a 2021–2026).

---

## 3. Anomalías medias

### A7 · El "rango calibrado" no calibra: es más angosto

`armado.py:367` remuestrea las ventanas ya existentes con `n_meses=1`, sin los escenarios de estrés
(`R[:historicos]`), y no compara contra ninguna cobertura medida.

| Plan | Rango del modelo (p10–p90) | "Rango calibrado" |
|---|---|---|
| Moderado 3 m | −4,10 % a +2,35 % | −3,64 % a +2,37 % |
| Alto 6 m | −7,34 % a +11,87 % | −6,80 % a +10,49 % |

Si el rango actual acierta ~50 % en la prueba histórica (meta 80 %), este remuestreo lo deja igual o peor.

### A8 · La regla de robustez elige mal a corto plazo

`planificador.elegir` toma, entre los repartos a menos de `robustez_pp` (0,25 pp) del máximo, el de menor riesgo. A
3 meses todo rinde entre −1 % y +1 %: 0,25 pp es casi todo el rendimiento. Moderado 3 m: el mejor admisible rendía
**−0,27 %** (45 % dólares) y eligió **−0,51 %** (55 % dólares) por tener menos riesgo **en dólares** (A1).

### A9 · Los costos no son parejos

- Se cobra 1,2 % de ida y vuelta a todo plan de 3 meses (decisión V5-4), que se come la prima de las acciones a ese
  plazo (≈ 1,15 %).
- La caución no paga costo (`liquidez: 0`), pero las letras sí (1,2 %) aunque se tengan hasta el vencimiento.
- Dólares quietos también paga 1,2 % (se compran como MEP).

### A10 · El peso de las crisis no depende del plazo

`peso_estres_pct = 4` se reparte en partes iguales entre 5 escenarios de estrés (cada uno 0,8 %), igual a 3, 6 y 12
meses. El impago pesa 0,8 % por ventana a cualquier plazo, mientras que la pérdida esperada de los bonos usa 3 %
anual: a 12 meses el escenario de impago pesa menos de la mitad de lo que dice el perfil.

---

## 4. Errores menores

- Las ventanas históricas no arrancan en 2007: arrancan en **09/2014** (3 y 6 m) y **01/2013** (12 m).
- La prima de Damodaran (4,62 %) es contra el bono del Tesoro a **10 años** (4,96 %) y se suma a la letra a 3
  meses (~4,3 %): subestima las acciones ~0,7 pp por año. *(A confirmar contra la página de Damodaran antes de
  corregir.)*
- En la base de desarrollo la clase "pesos" (letras) sigue vacía: la copia no se volvió a descargar después del
  arreglo G1. No es un error del código, pero explica que "pesos" tenga esperado 0 en la tabla.

## 5. Lo que sí está bien

El arreglo de la caución (H1), los cupones reinvertidos a la TIR, la prima con fuente y fecha, la pérdida por
impago desde el spread y los escenarios del dólar escalados por plazo. Cada fórmula por clase, **por separado**, es
razonable. El problema está en cómo se arman los escenarios y se compara todo.

---

## 6. Arreglo de raíz propuesto

Armar los escenarios **directamente en pesos reales** (un solo generador, C1 + C3 del documento estructural), de
modo que optimizar y medir ocurran en el mismo mundo:

| Clase | Escenario de la ventana, en pesos reales |
|---|---|
| Dólares quietos | `suba del CCL / inflación de esa ventana − 1` − costo |
| Pesos (caución, letras, CER) | `tasa de esa ventana / inflación de esa ventana − 1`; CER, `TIR real` conocida al comprar |
| Acciones y bonos en US$ | `(1 + rend. en US$) × suba del CCL / inflación − 1` |

Y el centrado, con una expectativa coherente: tipo de cambio real que vuelve a su media (con CPI de EE. UU. o, si
falta, con aviso explícito), con escenarios de **apreciación y de devaluación**, escalados por plazo.

Además:
1. El optimizador deja de ver "dólares quietos" como opción gratuita: con el riesgo real de A1, el optimizador lo
   usa menos solo.
2. La robustez (A8) se expresa en múltiplos del desvío del plazo, no en 0,25 pp fijos.
3. La calibración (A7) se mide contra la cobertura real del rango en la prueba de avance y se publica.
4. El peso de las crisis y del impago se escala con el plazo (A10).

**Cambia:** `escenarios_plan.py`, `riesgo/escenarios.py`, `real.py`, `planificador.py`, `armado.py`, `riesgo.ts`,
el golden y los 3.000 vectores de paridad (`scripts/exportar_vectores_motor.py`). Solo se actualizan con la
autorización de la etapa y con el motivo escrito en `decisiones_autonomas.md`.

### Pruebas que tienen que existir antes del código

1. **Riesgo del dólar quieto:** en pesos reales, el desvío del dólar quieto a 3, 6 y 12 meses coincide con el de la
   historia (±1 pp); y nunca es 0.
2. **Riesgo de los pesos:** el desvío de la caución en pesos reales a 3 meses es menor que el del S&P 500.
3. **Coherencia del dólar:** el supuesto del dólar es el mismo en el optimizador y en la medida contra la
   inflación (una sola función).
4. **Chance de perderle a la inflación** de un reparto y de cada clase sola, contra la historia: diferencia ≤ 10 pp
   o aviso visible.
5. **Plan moderado a 3 meses** con la caución disponible: no queda mal contra "100 % caución" en la medida que se
   muestra (o el plan lo dice).
6. **Determinismo:** misma base y configuración, mismo resultado.

---

## 7. Cómo se reprodujeron los números

Scripts de solo lectura sobre una **copia** de `%TEMP%\inversor-dev\inversor.db`, en el scratchpad de la sesión:

- `recalcular.py`: `aplicacion.planes.preparar` con el perfil `codigo/config/perfil.json` y la fecha 17/12/2026;
  imprime esperados, desvíos, p10/p90 por clase, macro del plazo y planes.
- `contraste.py`: `en_pesos_reales` clase por clase y la historia en pesos reales (CCL, SPY, BADLAR, inflación
  mensual del INDEC; ventanas superpuestas de fin de mes).
- `fr.py`: frontera y tope de cada plan.

Las cifras de la historia salen de **ventanas superpuestas** de 3, 6 y 12 meses: sirven para comparar niveles y
dispersión, no como muestras independientes. La caución se aproxima con BADLAR (no hay historia diaria de caución).
